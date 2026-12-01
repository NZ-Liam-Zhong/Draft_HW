import json,glob,csv
best={}
for f in glob.glob('rescore/*/rescore/*.json'):
    r=json.load(open(f)); s=r['scene']
    if 'error' in r: continue
    k=(r['by_action__palm_relaxed']['shown'], r['strict__palm_strict']['shown'], r['valid_runs_seen'])
    if s not in best or k>best[s][0]: best[s]=(k,r)
sample=[r['scene_id'] for r in csv.DictReader(open('/home/test/Desktop/doability_sample30.csv'))]
extra=[l.strip() for l in open('l2_extra20.txt')]
EVAL={s for s in sample if s.startswith('eval_')}  # Level 2b DOABLE via the eval harness (videos in bucket)
L1DEF={'egoinfinity__Video_ed2a305838d7','egoinfinity__raw_81aae0002258','egoinfinity__GX011133_b4e4e51e327b','egoinfinity__8435c2a298a249e292291837267632d8'}
keys=('strict__palm_strict','strict__palm_relaxed','by_action__palm_strict','by_action__palm_relaxed')
def row(s):
    if s in EVAL: return f"{s[:55]:55s} full task DOABLE (eval harness)"
    if s in L1DEF: return f"{s[:55]:55s} not attempted (Level 1 defect)"
    if s not in best: return f"{s[:55]:55s} no result yet"
    r=best[s][1]; a,b,c,d=(r[k] for k in keys)
    return f"{s[:55]:55s} strict {a['shown']:>2}/{a['of']:<2} (palm-relaxed {b['shown']:>2})   by-action {c['shown']:>2}/{c['of']:<2} (palm-relaxed {d['shown']:>2})"
out={}
for name,L in (('sample30',sample),('extra20',extra)):
    print('==',name)
    for s in L: print(row(s))
    for k in keys:
        n=sum(1 for s in L if (s in EVAL) or (s in best and best[s][1][k]['all_shown']))
        print(f"  ALL operations shown [{k}]: {n}/{len(L)}")
        out[f'{name}:{k}']=n
json.dump({s:v[1] for s,v in best.items()},open('rescore_merged.json','w'),indent=1)
