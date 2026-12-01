import json,sys,os,copy
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ev import load
OUT='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/out/'
def res(ref,orig):
    if isinstance(ref,int): return copy.deepcopy(orig[ref])
    r=copy.deepcopy(ref)
    if 'from' in r:
        b=copy.deepcopy(orig[r.pop('from')])
        for k,v in r.items():
            if k=='args': b['args'].update(v)
            else: b[k]=v
        return b
    return r
specs=json.load(open(sys.argv[1])); batch='batch_04'
tsv=open(OUT+batch+'_changes.tsv','a')
for s in specs:
    sid=s['sid']; t,src=load(sid); orig=t['success']['checks']
    core=[res(r,orig) for r in s.get('core',[])]
    det=[res(r,orig) for r in s.get('detail',[])]
    pro=[res(r,orig) for r in s.get('process',[])]
    for c in core:c['tier']='CORE'
    for c in det:c['tier']='DETAIL'
    for c in pro:c['tier']='PROCESS'
    used={r if isinstance(r,int) else r.get('from') for l in('core','detail','process') for r in s.get(l,[])}|set(s.get('dropped',[]))
    unref=[i for i in range(len(orig)) if i not in used]
    t['success']['checks']=core
    t['detail_checks']=det; t['level2_checks_v3']=pro
    t['not_modelled']=s.get('not_modelled',[]); t['rubric']='v3'
    if s.get('core_missing'): t['core_outcomes_missing_or_unmodelled']=s['core_missing']
    os.makedirs(OUT+sid,exist_ok=True)
    json.dump(t,open(OUT+sid+'/task.json','w'),indent=1)
    tsv.write('\t'.join([sid,str(len(core)),str(len(det)),str(len(pro)),','.join(t['not_modelled']),s.get('core_missing',''),(s.get('notes','')+f' [src={src}; unreferenced orig checks: {len(unref)}]').strip()])+'\n')
print('built',len(specs))
