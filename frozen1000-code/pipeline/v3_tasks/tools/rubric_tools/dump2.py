import json,sys
from pathlib import Path
sys.path.insert(0,'.')
R=Path('.')
sm=json.load(open('startmatch.json'))
exec(open('dump.py').read().split("p=Path(sys.argv[1])")[0])
sample=[l.rstrip('\n').split('\t') for l in open('sample50.txt')]
for n,(sid,path) in enumerate(sample,1):
    p=Path(path); r=sm[sid]; lines=[]
    def st(lvl,i):
        for c in r['checks']:
            if c['lvl']==lvl and c['i']==i:
                hs=c['hs']; h=c['hits']
                vals=sorted(set((bool(x[1]) if x[1] is not None else None, (round(x[2],4) if isinstance(x[2],(int,float)) else x[2])) for x in h),key=str)
                return f"  <<START hs={hs} meas={vals}>>"
        return "  <<START none>>"
    t=p/'twin/task.json'; src=None
    if t.exists(): d=json.load(open(t)); src='twin'
    elif (p/'doab/task_rss.json').exists(): d=json.load(open(p/'doab/task_rss.json')); src='rss'
    elif str(r['src']).startswith('measure_start'):
        u=r['src'].split(':',1)[1]
        import glob
        idx=[l.rstrip('\n').split('\t') for l in open('msdl/index.tsv')]
        f=[i for i,s,uu in idx if uu.endswith(u)][0]
        d={'success':{'checks':[c['check'] for c in json.load(open(f'msdl/{f}.json'))['checks']]}}; src='ms'
    else: d=None
    lines.append(f"### {n:02d} {p.name} [{src}]")
    if d:
        if src=='twin':
            lines.append("INSTR: "+d.get('instruction',''))
            lines.append("FINAL: "+' | '.join(d.get('final_state',[])))
        for i,c in enumerate(d['success']['checks']): lines.append(f"L1.{i}: "+fmt(c)[:400]+st('L1',i))
        for k in d:
            if k.startswith('level2_checks'):
                for i,c in enumerate(d[k]): lines.append(f"{k}.{i}: "+fmt(c)[:400]+st(k,i))
    open(f'dump2/{n:02d}.txt','w').write('\n'.join(lines)+'\n')
