import json,shutil,os,copy
S="openaoe__raw_019fd53f-e168-4f2d-988e-d864ce8af2c8_seg_1__t0201"; os.chdir(os.path.expanduser(f"~/rss/fixes6/{S}"))
if os.path.exists("staged_twin"): shutil.rmtree("staged_twin")
shutil.copytree("src/twin","staged_twin",ignore=shutil.ignore_patterns("*.npz","_twin_info*"))
t=json.load(open("src/twin/task.json")); ch=t["success"]["checks"]
assert ch[0]["measure"]=="height" and ch[0]["args"]=={"a":"cleaning_wipe"} and ch[0]["value"]==0.785
c=copy.deepcopy(ch[0]); c["level2_fixer6"]=("moved from Level 1 unchanged: held clause. final_state 'The cleaning wipe is lifted above the table to the right of the housing at the end' "
 "(the hand holds it in the reference). The limp 7x9.5 cm wipe cannot rest 35 mm above the table within 0.2 m of the housing: nothing that tall is in range (L1 agent tested the bowl rim: 0.218 m). "
 "Held-clause precedent (fixer1i 019ffb05, fixer1q 019ff122) + user rule: held clauses go to Level 2")
t["success"]["checks"]=ch[1:]
t.setdefault("level2_checks_fixer2",[]).append({"predicate":"held_lifted","clause":t["final_state"][2],"check":c,
  "note":"certified at Level 2 (wipe lowest particle >= 0.785 m while held, hold 0.5 s), never dropped or weakened; fixer6 2026-11-14"})
t.setdefault("native_coverage_fixer2",{})[t["final_state"][2]]="Level 1: distance(cleaning_wipe, housing) <= 0.2; Level 2: level2_checks_fixer2[held_lifted] (height >= 0.785 while held)"
json.dump(t,open("staged_twin/task.json","w"),indent=2); print("ok",len(ch),"->",len(t["success"]["checks"]))
