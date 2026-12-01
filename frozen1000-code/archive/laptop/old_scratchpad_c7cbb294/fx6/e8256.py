# fixer6: Video_8256 ignored-task-args conversion (Release K refuses unknown args)
import json,shutil,os,copy
S="egoinfinity__Video_8256a6813d4b"; os.chdir(os.path.expanduser(f"~/rss/fixes6/{S}"))
if os.path.exists("staged_twin"): shutil.rmtree("staged_twin")
shutil.copytree("src/twin","staged_twin",ignore=shutil.ignore_patterns("*.npz","_twin_info*"))
t=json.load(open("src/twin/task.json")); ch=t["success"]["checks"]; orig=copy.deepcopy(ch)
assert ch[3]["args"]=={"a":"cover_latch","min_breaks":1,"min_snaps":1}
new=[]
for i,c in enumerate(ch):
    if i==3: continue
    if c["measure"]=="containment" and "max_joint_position" in c["args"]:
        assert c["args"]["b"]=="tray_1" and c["args"]["max_joint_position"]==0.005
        c=copy.deepcopy(c); del c["args"]["max_joint_position"]
        c["converted_fixer6"]="max_joint_position 0.005 split into the separate check joint_position(tray_1, tray_1_joint) <= 0.005 (Release K refuses the key; ADVICE CONVERT)"
    new.append(c)
new.append({"measure":"joint_position","args":{"a":"tray_1","joint":"tray_1_joint"},"op":"<=","value":0.005,"units":"m","hold_s":1.0,
  "holds_at_start":True,"converted_fixer6":"from containment.max_joint_position 0.005 on checks 4-6 (twin evaluation.py: |tray_1 travel| <= 0.005; travel lower limit 0, so q <= 0.005 is the same). The tray is closed at the start, so this split-out check holds there; the paper containment checks it qualified do not."})
c3=dict(orig[3]); c3["level2_fixer6"]=("moved from Level 1 unchanged: min_breaks/min_snaps count the latch's break and re-snap events over the run (history). "
  "Release K refuses them at Level 1; ADVICE: LEVEL 2. The final state alone (snapped) is the start state.")
t["success"]["checks"]=new
t.setdefault("level2_checks_fixer2",[]).append({"predicate":"cover_opened_and_resnapped","clause":t["final_state"][3],"check":c3,
  "note":"certified at Level 2 (cover_latch snapped with >=1 break and >=1 snap over the run), never dropped or weakened; fixer6 2026-11-14"})
t.setdefault("native_coverage_fixer2",{})[t["final_state"][3]]="Level 2: level2_checks_fixer2[cover_opened_and_resnapped] (mechanism_state cover_latch == snapped, min_breaks 1, min_snaps 1)"
json.dump(t,open("staged_twin/task.json","w"),indent=2)
print(len(orig),"->",len(new))
