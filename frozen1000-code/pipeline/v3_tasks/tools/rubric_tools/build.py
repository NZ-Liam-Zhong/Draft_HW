import json,sys
from pathlib import Path
exec(open('cls.py').read())
exec(open('dump.py').read().split("p=Path(sys.argv[1])")[0])
sm=json.load(open('startmatch.json'))
sample=[l.rstrip('\n').split('\t') for l in open('sample50.txt')]
idx=[l.rstrip('\n').split('\t') for l in open('msdl/index.tsv')]
def parse(sel):
    out=[]
    for part in sel.split(','):
        if '-' in part: a,b=part.split('-'); out+=list(range(int(a),int(b)+1))
        else: out.append(int(part))
    return out
def checks_of(sid,path):
    p=Path(path); r=sm[sid]
    if (p/'twin/task.json').exists():
        d=json.load(open(p/'twin/task.json')); L={'L1':d['success']['checks']}
        for k in d:
            if k.startswith('level2_checks'): L[k]=d[k]
        return L,'twin/task.json'
    if (p/'doab/task_rss.json').exists(): return {'L1':json.load(open(p/'doab/task_rss.json'))['success']['checks']},'doab/task_rss.json'
    if str(r['src']).startswith('measure_start'):
        u=r['src'].split(':',1)[1]; f=[i for i,s,uu in idx if uu.endswith(u)][0]
        return {'L1':[c['check'] for c in json.load(open(f'msdl/{f}.json'))['checks']]},'converted (doab_out measure_start)'
    return None,'task_definition.json predicates (converted at run time)'
def startval(sid,lvl,i):
    for c in sm[sid]['checks']:
        if c['lvl']==lvl and c['i']==i:
            if c['hits']:
                vs=sorted(set(('pass' if h[1] else ('pending' if h[1] is None else 'fail'))+':'+str(round(h[2],4) if isinstance(h[2],float) else h[2]) for h in c['hits']))
                return 'measured '+' / '.join(vs)
            if c['hs'] is not None: return f"author holds_at_start={c['hs']}"
    return ''
def subj(c):
    a=c.get('args',{}); f=lambda x: short(x) if isinstance(x,str) else (short(x.get('frame','inline')) if isinstance(x,dict) else str(x))
    return f(a.get('a')), (f(a.get('b')) if a.get('b') is not None else (a.get('joint') or ''))
rows=[]; problems=[]
ST=json.load(open('static_start.json'))
hdr=['n','scene','list','idx','measure','a','b','op','value','tier','tol_change','flags','start_state','note']
for n,(sid,path) in enumerate(sample,1):
    s=S50[n]; scene=Path(path).name
    L,src=checks_of(sid,path)
    if s['pred']:
        for i,(pr,t,tol,fl,note) in enumerate(s['pred']):
            rows.append([n,scene,'native_pred',i,pr.split('(')[0],pr,'','','',t,tol,fl,('native source_initial: false at start' if (pr.startswith('OnTop(gum') or pr.startswith('Inside')) else 'not measured; true at start by construction (qualifier/preservation)'),note])
    else:
        seen={}
        for sel,t,tol,fl,note in s['rules']:
            lst='L1'
            if ':' in sel: lst,sel=sel.split(':')
            for i in parse(sel):
                if (lst,i) in seen: problems.append(f'{n} dup {lst}.{i}')
                seen[(lst,i)]=1
                if lst not in L or i>=len(L[lst]): problems.append(f'{n} missing {lst}.{i}'); continue
                c=L[lst][i]
                if 'check' in c and 'measure' not in c: c=c['check']
                a,b=subj(c)
                sv=startval(sid,lst,i)
                if not sv.startswith('measured'):
                    k=[v for kk,v in ST.items() if scene.startswith(kk.split('|')[0]) and kk.split('|')[1]==str(i)] if lst=='L1' else []
                    if k and not k[0].startswith('nopose') and k[0]!='None': sv=('static(manifest) '+k[0]+'; '+sv).strip('; ')
                rows.append([n,scene,lst,i,c.get('measure'),a,b,c.get('op'),c.get('value'),t,tol,fl,sv,note])
        for lst,cl in L.items():
            for i in range(len(cl)):
                if (lst,i) not in seen: problems.append(f'{n} unclassified {lst}.{i}')
    for (o,fl,note) in s['missing']:
        t='PROCESS' if fl.startswith('PROCESS') else 'CORE (add)'
        rows.append([n,scene,'(missing)','','','','','','',t,'add',fl.replace('PROCESS','').strip(', '),'n/a (check to be written; must fail at start)',o+(' -- '+note if note else '')])
with open('trial50.tsv','w') as f:
    f.write('\t'.join(hdr)+'\n')
    for r in rows: f.write('\t'.join(str(x).replace('\t',' ').replace('\n',' ') for x in r)+'\n')
print(len(rows),'rows'); print('\n'.join(problems) or 'no problems')
