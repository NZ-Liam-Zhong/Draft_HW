import json,sys,os,re
from pathlib import Path
def short(v):
    if isinstance(v,str):
        if v.startswith('/World') or v.startswith('/root'):
            parts=v.split('/'); return '/'.join(parts[-3:]) if parts[-1] in('base_link',) else '/'.join(parts[-2:])
        return v
    if isinstance(v,dict):
        return {k:short(x) for k,x in v.items() if k not in('convention','source','note','notes')}
    if isinstance(v,list):
        if len(v)>8 and all(isinstance(x,(int,float)) for x in v): return f"[{len(v)} nums]"
        return [short(x) for x in v]
    if isinstance(v,float): return round(v,4)
    return v
def fmt(c):
    s=f"{c.get('measure')} {json.dumps(short(c.get('args',{})),separators=(',',':'))} {c.get('op')} {c.get('value')}"
    extra={k:c[k] for k in c if k not in('measure','args','op','value','source','predicate','pred_args','units')}
    if 'units' in c: s+=f" {c['units']}"
    if extra: s+="  "+json.dumps(short(extra),separators=(',',':'))[:600]
    return s
p=Path(sys.argv[1]); sid=p.name
out=[f"### {sid}"]
t=p/'twin/task.json'
if t.exists():
    d=json.load(open(t))
    out.append("INSTR: "+d.get('instruction',''))
    out.append("FINAL: "+' | '.join(d.get('final_state',[])))
    out.append("INIT: "+' | '.join(d.get('initial_state',[])))
    out.append("SUCC: "+(d.get('success',{}).get('description') or ''))
    out.append("OBJS: "+', '.join(f"{o['name']}({o.get('material','')[:6]},{o.get('role','')[:5]})" for o in d.get('objects',[])))
    for i,c in enumerate(d['success'].get('checks',[])): out.append(f"L1.{i}: "+fmt(c))
    for k in d:
        if k.startswith('level2_checks'):
            for i,c in enumerate(d[k]): out.append(f"{k}.{i}: "+fmt(c))
        if k.startswith('check_edits') or k.startswith('native_cov'):
            out.append(f"{k}: "+json.dumps(d[k])[:800])
    n=d.get('notes','')
    if isinstance(n,list): n=' | '.join(map(str,n))
    out.append("NOTES: "+str(n)[:2500])
else:
    td=json.load(open(p/'task_definition.json'))
    out.append("EVAL-PACKAGE. INSTR: "+str(td.get('task'))+" / robot_instr: "+str(td.get('robot_task_instruction')))
    out.append("ORIG_FINAL: "+' | '.join(td.get('original_final_success_conditions') or []))
    out.append("UNCERT: "+' | '.join(map(str,td.get('original_uncertainties') or [])))
    sc=td.get('success_conditions',{})
    for i,c in enumerate(sc.get('all_scene_predicates',[])): out.append(f"PRED.{i}: {c['predicate']}({', '.join(c['args'])}) [{c.get('check')}]")
    for i,c in enumerate(sc.get('voter_checked_clauses',[])): out.append(f"VOTER.{i}: {c['predicate']}({c.get('native_object_ids')})")
    tr=p/'doab/task_rss.json'
    if tr.exists():
        d=json.load(open(tr))
        for i,c in enumerate(d['success']['checks']): out.append(f"L1.{i}: "+fmt(c))
        out.append("NOT_CONVERTED: "+' | '.join(d.get('not_converted',[]))[:800])
        for k in d:
            if k.startswith('level2'):
                for i,c in enumerate(d[k]): out.append(f"{k}.{i}: "+fmt(c))
    else: out.append("NO task_rss.json (checks converted at run time by convert_eval from PRED list)")
    out.append("INITIAL_GOAL_CHECK: "+json.dumps(td.get('initial_goal_check',{}).get('verdict'))+" native_initial_goal_false="+str(td.get('native_initial_goal_false')))
    bs=json.load(open(p/'BENCHMARK_STATUS.json')); out.append("STATUS: "+bs.get('reason','')[:600])
    out.append("OBJ_IDS: "+str(td.get('task_object_ids')))
for f in ('status.json',):
    pass
print('\n'.join(out))
