import json,os,sys
from pathlib import Path
R=Path('/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rubric')
idx=[l.rstrip('\n').split('\t') for l in open(R/'msdl/index.tsv')]
sample=[l.rstrip('\n').split('\t') for l in open(R/'sample50.txt')]
def key(c): return json.dumps({k:c.get(k) for k in ('measure','args','op','value')},sort_keys=True)
def load_checks(p):
    p=Path(p); t=p/'twin/task.json'
    if t.exists():
        d=json.load(open(t)); L=[('L1',i,c) for i,c in enumerate(d['success']['checks'])]
        for k in d:
            if k.startswith('level2_checks'): L+= [(k,i,c) for i,c in enumerate(d[k])]
        return L,'twin/task.json'
    t=p/'doab/task_rss.json'
    if t.exists():
        d=json.load(open(t)); return [('L1',i,c) for i,c in enumerate(d['success']['checks'])],'doab/task_rss.json'
    return None,None
out={}
for sid,path in sample:
    ms=[]
    for n,s,u in idx:
        if s!=sid: continue
        base=os.path.basename(path); comps=u.split('/')
        if not any(c==base or c==sid or c.startswith(base+'__') or c.startswith(sid+'__') for c in comps): continue
        try: d=json.load(open(R/f'msdl/{n}.json'))
        except Exception as e: continue
        ms.append((u.replace('gs://rss-frozen1000-sync/',''),d))
    L,src=load_checks(path)
    rec={'src':src,'ms_files':[m[0] for m in ms],'checks':[]}
    if L is None and ms:
        # take checks from the doab_out measure_start (runtime-converted)
        u,d=ms[-1]; L=[('L1',i,c['check']) for i,c in enumerate(d['checks'])]; rec['src']='measure_start:'+u
    if L is None: out[sid]=rec; continue
    for lvl,i,c in L:
        k=key(c); hits=[]
        for u,d in ms:
            for e in d['checks']:
                if key(e['check'])==k: hits.append((u,e.get('pass'),e.get('value'))); break
        rec['checks'].append({'lvl':lvl,'i':i,'hs':c.get('holds_at_start'),'hits':hits})
    out[sid]=rec
json.dump(out,open(R/'startmatch.json','w'),indent=1)
for sid,r in out.items():
    ch=r['checks']; m=sum(1 for c in ch if c['hits']); 
    sp=sum(1 for c in ch if c['hits'] and any(h[1] for h in c['hits']))
    print(f"{sid[:55]:55s} src={str(r['src'])[:22]:22s} ms={len(r['ms_files'])} checks={len(ch)} matched={m} start_pass={sp}")
