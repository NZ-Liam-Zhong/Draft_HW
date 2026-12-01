import json
R='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite'
p=f'{R}/v3/caryx__EM1-1358/task.json'
t=json.load(open(p))
core=[{"measure":"count","args":{"prefix":"tissue_","n_items":3,"check":{"measure":"containment","args":{"b":"dustpan_inside"},"op":">=","value":0.8}},"op":">=","value":3,"hold_s":1.0,"holds_at_start":False}]
on=[c for c in t['success']['checks'] if 'on' in str(c['measure']) and c['args'].get('a')=='dustpan'][0]
on_d={"measure":"on","args":{"a":"dustpan","b":"marble_table"},"op":">=","value":0.5,"holds_at_start":True,"demoted_by":"rule f: holds at start (negative control)"}
t['success']['checks']=core
t['detail_checks']=[on_d]+t['detail_checks']
t.setdefault('rule_f_notes',[]).append('EM1-1358: CORE on(dustpan, marble_table) holds at start -> DETAIL; count args hand-respelled (soft point share >=0.8)')
json.dump(t,open(p,'w'),indent=2)
