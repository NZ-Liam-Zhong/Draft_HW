import json,os,re,sys
from lib5 import *
B=[x for x in open('/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/batch_09').read().split('\n') if x]
def alltext(s):
    p=resolve(s); t=''
    for f in ['isaac/manifest.json','twin/task.json','twin/scene.py','doab/task_rss.json','task_definition.json','doab/goal_c0.json']:
        q=p+'/'+f
        if os.path.exists(q): t+=open(q,errors='ignore').read()
    return t
bad=[];nmu={}
for s in B:
    f=OUT+s+'/task.json'
    if not os.path.exists(f): bad.append((s,'MISSING OUTPUT'));continue
    o=json.load(open(f)); t=alltext(s)
    cks=[('core',c) for c in o['success']['checks']]+[('det',c) for c in o['detail_checks']]+[('l2',c) for c in o['level2_checks_v3']]
    for tier,c in cks:
        if not c.get('measure'): bad.append((s,'no measure',tier))
        if str(c['measure']).startswith('NEEDS_MEASURE:'): nmu[c['measure']]=nmu.get(c['measure'],0)+1
        a=c.get('args',{})
        names=[a[k] for k in ('a','b') if isinstance(a.get(k),str)]+[x for x in a.get('items',[]) if isinstance(x,str)]
        for n in names:
            if n.startswith('NEEDS_NAME') : continue
            if n not in t and n not in json.dumps(c.get('interim_permutation_tolerant',''))and not re.search(r'_[ij]$',n): bad.append((s,'name?',n))
        for i in c.get('interim_permutation_tolerant',[]): pass
    if not o['success']['checks'] and 'NO_CORE' not in o.get('v3_attention',''): bad.append((s,'empty core without NO_CORE'))
    if o.get('rubric')!='v3': bad.append((s,'rubric'))
print('bad',len(bad)); 
for b in bad[:40]: print(b)
print(sorted(nmu.items(),key=lambda x:-x[1]))
