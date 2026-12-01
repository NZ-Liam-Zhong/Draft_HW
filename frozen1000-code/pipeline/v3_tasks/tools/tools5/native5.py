import json,re,sys
from lib5 import *
B=[x for x in open('/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/batch_05').read().split('\n') if x]
rows=[];attn=[]
def build(sid):
    k,d=load(sid)
    if k!='native' or 'ring_1' in json.dumps(d.get('success_conditions',{}))[:3000]: return None
    ins=d['task']; P=d['success_conditions']['all_scene_predicates']
    bind=set(d.get('native_object_bindings',{}))
    main=[p for p in P if p['predicate'] in('Inside','OnTop')]
    if not main: return None
    obj,tgt=main[0]['args']
    inside=bool(re.search(r'\b(inside|into|in)\b',ins))
    up='upright' in ins
    core=[];det=[];proc=[]
    if inside: core.append(N('containment','>=',1.0,a=obj,b=tgt,note='rigid: whole object inside the cavity; grader tests origin only unless vertex mode'))
    else: core.append(N(nm_('on'),'==',True,a=obj,b=tgt,min_footprint_overlap=0.5,note='supported by target, >=50% footprint overlap'))
    if up: core.append(N('upright','>=',0.906,a=obj,note='tilt <= 25 deg (cos 25)'))
    for p in P:
        a=p['args']
        if p['predicate']=='OnTop' and a[0]==tgt and a[1]!=obj:
            det.append(N(nm_('on'),'==',True,a=tgt,b=a[1],note='preservation: support stays on table'))
        if p['predicate']=='Upright' and a[0]==tgt and a[0]!=obj:
            det.append(N('upright','>=',0.906,a=tgt,note='preservation: container stays upright'))
    seen=[];dd=[]
    for c in det:
        if c not in dd: dd.append(c)
    proc.append(N('hands_clear','>=',0.05,a=obj,note='released/clear: generic settle rule'))
    bad=[n for n in (obj,tgt) if n not in bind]
    o={'scene_id':sid,'instruction':ins,'source':'task_definition.json (native package; no measure checks stored)','success':{'description':ins,'checks':core},'detail_checks':dd,'level2_checks_v3':proc,'not_modelled':[],'not_modelled_checks':[],'rubric':'v3','v3_notes':'native predicates rewritten; measure names from released vocabulary; NEEDS_MEASURE:on = support/footprint overlap'}
    if bad: o['v3_attention']='NEEDS_NAME:'+','.join(bad)
    os.makedirs(OUT+sid,exist_ok=True); json.dump(o,open(OUT+sid+'/task.json','w'),indent=1)
    return [sid,len(core),len(dd),len(proc),'','', ('NEEDS_NAME '+','.join(bad)) if bad else ('inside' if inside else 'on')+(' +upright' if up else '')]
for s in B:
    r=build(s)
    if r: rows.append(r)
open('/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/tools5/native_rows.json','w').write(json.dumps(rows))
print(len(rows)); print([r[0][-8:] for r in rows if 'NEEDS_NAME' in r[6]])
