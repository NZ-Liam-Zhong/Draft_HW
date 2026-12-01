# fixer6: GX011187 ignored-task-args conversion (Release K refuses require_event(s), support_joint, support_upper)
import json,shutil,os,copy
S="egoinfinity__GX011187_3a3f68cfc2e6"; os.chdir(os.path.expanduser(f"~/rss/fixes6/{S}"))
if os.path.exists("staged_twin"): shutil.rmtree("staged_twin")
shutil.copytree("src/twin","staged_twin",ignore=shutil.ignore_patterns("*.npz","_twin_info*"))
t=json.load(open("src/twin/task.json")); ch=t["success"]["checks"]; orig=copy.deepcopy(ch)
L2=t.setdefault("level2_checks_fixer2",[]); cov=t.setdefault("native_coverage_fixer2",{})
fs=t["final_state"]
def l2(pred,clause,c,why):
    c=copy.deepcopy(c); c["level2_fixer6"]="moved from Level 1 unchanged: "+why
    L2.append({"predicate":pred,"clause":clause,"check":c,"note":"certified at Level 2, never dropped or weakened; fixer6 2026-11-14"})
# c0, c2: history maxima gated on events (require_event): history over the run
assert ch[0]["args"]["require_event"]=="support_seated" and ch[2]["args"]["require_event"]=="timer_started"
l2("board_opened_and_propped",fs[1],orig[0],"history maximum_since_reset gated on the support_seated event (Release K refuses require_event; ADVICE: LEVEL 2)")
l2("timer_set",fs[2],orig[1],"history maximum_since_reset of the MIN button (a press during the run); kept with c0/c2 so the whole timer clause is certified together")
l2("timer_started",fs[2],orig[2],"history maximum_after_timer_setting gated on the timer_started event (Release K refuses require_event; ADVICE: LEVEL 2)")
l2("closed_after_events",fs[0],orig[3],"current_after_events gated on require_events [opened, support_seated, timer_started] (Release K refuses require_events/support_joint/support_upper; ADVICE: LEVEL 2 + CONVERT)")
new=[]
c=copy.deepcopy(orig[3]); 
for k in ("history","require_events","support_joint","support_upper"): c["args"].pop(k)
c["holds_at_start"]=True
c["converted_fixer6"]="final-state part of the original check 3 (board_hinge <= 0.04 rad, deck closed, hold 1 s). The event gate (opened, support_seated, timer_started) is in level2_checks_fixer2[closed_after_events]. The board starts folded, so the final-state part holds at the start."
new.append(c)
new.append({"measure":"joint_position","args":{"a":"slant_board","joint":"support_hinge"},"op":"<=","value":0.08,"units":"rad","hold_s":1.0,"holds_at_start":True,
  "converted_fixer6":"from check 3 support_joint 'support_hinge' + support_upper 0.08 (ADVICE CONVERT: a separate joint_position check). Bracket stowed; holds at the start."})
for k in (0,1,2): pass
t["success"]["checks"]=new
cov[fs[1]]="Level 2: level2_checks_fixer2[board_opened_and_propped]"; cov[fs[2]]="Level 2: level2_checks_fixer2[timer_set, timer_started]"
cov[fs[0]]="Level 1: board_hinge <= 0.04 + support_hinge <= 0.08 (final state); Level 2: level2_checks_fixer2[closed_after_events]"
t["level1_note_fixer6"]="Every Level-1 check left is the folded final state, which is also the start state (not-applicable class: holds at start). Checks 0-2 are history (maxima since reset, event-gated) and go to Level 2 unchanged."
json.dump(t,open("staged_twin/task.json","w"),indent=2)
json.dump({"poses":{},"joints":{},"mechanisms":{}},open("goal_folded.json","w"))
print(len(orig),"->",len(new),"L2",len(L2))
