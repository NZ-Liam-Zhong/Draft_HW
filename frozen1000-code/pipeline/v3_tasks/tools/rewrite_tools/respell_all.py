import json,os,re,sys,copy,glob,collections
sys.path.insert(0,'/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/grader_v3/deliver')
import respell_v3 as R3
R='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite'
RNG=re.compile(r'^(.*?)(\d+)\.\.(?:.*?)(\d+)$')
def expand(g):
    if isinstance(g,list): return g
    if not isinstance(g,str): return None
    parts=[p.strip() for p in g.split(',')]
    out=[]
    for p in parts:
        m=RNG.match(p)
        if m and '*' not in p:
            pre,a,b=m.group(1),m.group(2),m.group(3)
            # "part_1..part_6" -> pre='part_' ; "ring_0..ring_2"; "chip_fragment_001..006"
            if '..' in p and not p.split('..')[1].startswith(pre) and len(b)<=len(a): pass
            w=len(a) if a.startswith('0') else 0
            out+= [f'{pre}{str(i).zfill(w)}' for i in range(int(a),int(b)+1)]
        else: out.append(p)
    return out
def simple_name(x): return isinstance(x,str) and re.fullmatch(r'[A-Za-z0-9_\-]+',x) is not None
ANNOT={'note','pouch','bag','box','ids','range_ids','of_n','tier'}
def norm(c):
    """-> check in respell_v3 count input form, or raise ValueError('shape')."""
    a=dict(c['args']); a={k:v for k,v in a.items() if not k.startswith('note') or k in()}
    for k in ('pouch','bag','box','ids','range_ids'): a.pop(k,None)
    a.pop('fraction_of',None); 
    if isinstance(a.get('of'),int) and 'group' in a: a.pop('of')
    frac=False
    if a.get('fraction') is True: frac=True; a.pop('fraction')
    thr=a.pop('min_fraction',None)
    sub=None; group=None
    if 'sub_check' in a and 'group' in a:
        group=a.pop('group'); sub=a.pop('sub_check')
        if isinstance(sub,dict) and 'args' not in sub:
            sub={'measure':sub['measure'],'args':{k:v for k,v in sub.items() if k not in('measure','op','value')},**{k:sub[k] for k in('op','value') if k in sub}}
        if isinstance(sub,str) and sub.startswith('containment(b=') and 'inline' in sub: raise ValueError('shape: inline ranges string')
    elif set(a)<={'items','within','basis'} and str(a.get('basis','')).startswith('mechanism_state=='):
        group=a.pop('items'); a.pop('within'); sub={'measure':'mechanism_state','args':{},'op':'==','value':a.pop('basis').split('==')[1]}
    elif set(a)<={'items','basis','near','max_dist'} and a.get('basis')=='distance' and simple_name(a.get('near')):
        group=a.pop('items'); sub={'measure':'distance','args':{'b':a.pop('near')},'op':'<=','value':a.pop('max_dist')}; a.pop('basis')
    elif set(a)<={'group','state','ref','max_dist','n_min'} and a.get('state') in('on_badge','on_pin') and simple_name(a.get('ref')):
        group=a.pop('group'); a.pop('state'); sub={'measure':'distance','args':{'b':a.pop('ref')},'op':'<=','value':a.pop('max_dist')}; a.pop('n_min',None)
    elif set(a)<={'items','measure_of','region','min_fraction'} and a.get('measure_of')=='containment':
        group=a.pop('items'); sub={'measure':'containment','args':{'b':a.pop('region')}}; a.pop('measure_of')
    elif 'items' in a and 'within' in a and a.get('basis')=='containment' and (isinstance(a['within'],dict) or simple_name(a['within'])):
        group=a.pop('items'); sub={'measure':'containment','args':{'b':a.pop('within')}}; a.pop('basis')
    elif 'items' in a and 'region' in a and a.get('rel')=='containment' and set(a)<= {'items','region','rel'}:
        group=a.pop('items'); sub={'measure':'containment','args':{'b':a.pop('region')}}; a.pop('rel')
    elif 'group' in a and 'inside' in a and simple_name(a['inside']) and set(a)<= {'group','inside','mode'}:
        group=a.pop('group'); sub={'measure':'containment','args':{'b':a.pop('inside')}}; a.pop('mode',None)
    elif 'group' in a and 'in' in a and simple_name(a['in']) and set(a)<={'group','in','min'}:
        group=a.pop('group'); sub={'measure':'containment','args':{'b':a.pop('in')}}; a.pop('min',None)
    elif 'group' in a and 'on' in a and simple_name(a['on']) and set(a)<={'group','on'}:
        group=a.pop('group'); sub={'measure':'on','args':{'b':a.pop('on')}}
    elif 'group' in a and 'b' in a and simple_name(a['b']) and set(a)<={'group','b'}:
        group=a.pop('group'); sub={'measure':'containment','args':{'b':a.pop('b')}}
    elif set(a)<={'of','members','target','k'} and isinstance(a.get('of'),dict) and 'members' in a:
        group=a.pop('members'); of=a.pop('of'); a.pop('k',None)
        ok=of['measure'] in('containment','distance','mechanism_state','upright') and 'op' in of and 'value' in of
        extra={k:v for k,v in of.items() if k not in('measure','op','value')}
        if not ok or (of['measure'] in('containment','distance')) != ('target' in a): raise ValueError('shape: of/members')
        if 'target' in a: extra['b']=a.pop('target')
        sub={'measure':of['measure'],'args':extra,'op':of['op'],'value':of['value']}
    elif set(a)<={'items','state','basis'} and a.get('state') in('loose','snapped','seated') and (a.get('basis') in (None,'mechanism_state')):
        group=a.pop('items'); sub={'measure':'mechanism_state','args':{},'op':'==','value':a.pop('state')}; a.pop('basis',None)
    elif set(a)<={'group','state','n_min'} and a.get('state') in('loose','snapped','seated'):
        group=a.pop('group'); sub={'measure':'mechanism_state','args':{},'op':'==','value':a.pop('state')}; a.pop('n_min',None)
    elif set(a)<={'mechanisms','state'}:
        group=a.pop('mechanisms'); sub={'measure':'mechanism_state','args':{},'op':'==','value':a.pop('state')}
    else: raise ValueError('shape: '+','.join(sorted(a)))
    if a: raise ValueError('shape: leftover '+','.join(sorted(a)))
    if isinstance(sub,dict) and thr is not None and sub.get('measure')=='containment' and 'op' not in sub: sub.update(op='>=',value=thr)
    g=expand(group)
    if g is None: raise ValueError('shape: group')
    if len(g)==1 and not g[0].endswith('*') and not g[0].endswith('_') : g=g  # single item list
    gg=g if len(g)>1 or g[0].endswith('*') or g[0].endswith('_') else g
    out={k:v for k,v in c.items() if k not in('args','measure','interim','interim_permutation_tolerant','interim_checks')}
    out['measure']='NEEDS_MEASURE:count'; out['args']={'group':gg if isinstance(gg,list) and (len(gg)>1) else gg[0] if len(gg)==1 else gg,'sub_check':sub}
    return out,frac
def fix_group(args,sub):
    # mechanism_state per-item arg: respell leaves args as given; count injects 'a' per item (per doc: sub-check without `a`)
    return args
def process(c,notes):
    m=c.get('measure','')
    if not m.startswith('NEEDS_MEASURE:'): return c
    n=m.split(':',1)[1]
    if n=='count':
        try: c2,frac=norm(c)
        except (ValueError,KeyError) as e: raise ValueError(str(e))
        r=R3.respell(c2,notes)
        if frac: r['measure']='fraction'
        for k in('interim','interim_permutation_tolerant','interim_checks'):
            pass
        return r
    if n=='on_support' or n=='supported_on':
        a=dict(c['args']); 
        if 'group' in a: raise ValueError('on_support group')
        c2=dict(c); c2['measure']='NEEDS_MEASURE:on'; c2['args']={'a':a['a'],'b':a['b'],'min_footprint_overlap':a.get('footprint_overlap',0.5)}
        return R3.respell(c2,notes)
    return R3.respell(c,notes)
def do(task):
    notes=[];left=[]
    for where in('core','detail'):
        L=task['success']['checks'] if where=='core' else task.get('detail_checks')
        if not L: continue
        for i,c in enumerate(L):
            try: L[i]=process(c,notes)
            except (ValueError,KeyError) as e: left.append((where,c.get('measure'),str(e)[:80]))
    task.setdefault('settle_s',4.0)
    task['respell_v3']=True
    return notes,left
if __name__=='__main__':
    ad=[l.strip() for l in open(R+'/all_dirs.txt') if l.strip()]
    rep={}
    for sid in ad:
        f=f'{R}/out/{sid}/task.json'
        if not os.path.exists(f): f=f'{R}/out/{sid.split("__",1)[-1]}/task.json'
        t=json.load(open(f))
        notes,left=do(t)
        os.makedirs(f'{R}/v3/{sid}',exist_ok=True)
        json.dump(t,open(f'{R}/v3/{sid}/task.json','w'),indent=2)
        rep[sid]={'notes':notes,'left':left}
    json.dump(rep,open(R+'/respell_report.json','w'))
    c=collections.Counter(); 
    for s,v in rep.items():
        for w,m,e in v['left']: c[(w,m,e.split(':')[0])]+=1
    print(sum(1 for v in rep.values() if v['left']),'scenes with leftovers'); 
    for k,v in c.most_common(): print(v,k)
