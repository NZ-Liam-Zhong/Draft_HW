import json,os,sys
sys.path.insert(0,'/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/grader_v3/dev')
import doab_eval as D
R='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/'
bad=[];n=0;changed=[]
for s in sorted(os.listdir(R+'v3')):
    try: t=json.load(open(R+'v3/'+s+'/task.json'))
    except Exception as e: bad.append((s,'json',str(e)));continue
    cs=[c for c in t['success']['checks'] if c.get('name')=='no_object_off_surface']
    if not cs: continue
    if len(cs)!=1: bad.append((s,'dup'));continue
    c=cs[0]; n+=1; changed.append(s)
    a=c['args']
    try:
        assert c['measure']=='count' and c['op'] in D.OPS
        assert not D.unknown_args('count',a),D.unknown_args('count',a)
        sub=a['check']; assert sub['measure'] in D.COUNT_SUB_MEASURES and sub['op'] in D.OPS and not (set(sub)-{'measure','args','op','value','units'})
        sa=dict(sub['args']); assert sa.pop('frame')=='world'; sa['_world_z']=True
        assert not D.unknown_args('height',sa) and not D.unknown_region_keys(sa)
        assert 'a' not in sa and isinstance(sub['value'],(int,float))
        if 'items' in a:
            assert a['items'] and len(set(a['items']))==len(a['items']) and all(isinstance(x,str) and x for x in a['items']) and 'exclude' not in a
            D.v3_group(a,{})
        else:
            assert a['match']=='*'
        assert a['statistic']=='fraction' and 'note' in c and 'generic (user 2026-11-28)' in c['note']
        # core holds at start by construction: T below every start z
        old=json.load(open(R+'v3_pre_offtable/'+s+'/task.json'))
        assert t['success']['checks'][:-1]==old['success']['checks'] and {k:v for k,v in t.items() if k!='success'}=={k:v for k,v in old.items() if k!='success'}
    except Exception as e: bad.append((s,repr(e)[:120]))
print('checked',n,'bad',len(bad)); print(bad[:10])
open('/tmp/offt/changed_sids.txt','w').write('\n'.join(changed)+'\n')
