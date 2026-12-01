import json,os,re
from lib5 import *
B=[x for x in open('../batch_09').read().split('\n') if x]
def alltext(s):
    p=resolve(s); t=''
    for f in ['isaac/manifest.json','twin/task.json','twin/scene.py','doab/task_rss.json']:
        q=p+'/'+f
        if os.path.exists(q): t+=open(q,errors='ignore').read()
    return t
bad=[];tot={}
for s in B:
    o=json.load(open(OUT+s+'/task.json')); t=alltext(s)
    json.dumps(o)
    cks=o['success']['checks']+o['detail_checks']+o['level2_checks_v3']+o['not_modelled_checks']
    tot[s]=(len(o['success']['checks']),len(o['detail_checks']),len(o['level2_checks_v3']))
    for c in cks+[i for c in cks for i in c.get('interim_permutation_tolerant',[])]:
        if 'measure' not in c: bad.append((s,'nomeasure'))
        a=c.get('args',{})
        vals=[a.get(k) for k in('a','b','ref')]+list(a.get('items',[]) if isinstance(a.get('items'),list) else [])
        for v in vals:
            if isinstance(v,str) and v and not v.startswith('NEEDS_NAME') and not re.search(r'[ *]',v) and v not in t: bad.append((s,'name',v))
    if 'instruction' not in o: bad.append((s,'ins'))
print(len(bad),bad[:20]); print(sum(v[0] for v in tot.values()),sum(v[1] for v in tot.values()),sum(v[2] for v in tot.values()))
json.dump(tot,open('tot.json','w'))
