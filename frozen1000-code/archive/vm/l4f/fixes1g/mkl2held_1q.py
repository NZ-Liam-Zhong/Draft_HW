# fixer1q: twin_l2 for 019ff122 = containment(gather_bundle, packing_sleeve) >= 0.15 moved unchanged to level2_checks_fixer2[held_inserted]
import json,shutil,os
S="openaoe__raw_019ff122-b314-4e54-9e71-e3818f6659e0_seg_1__t0000"
src,dst=f"{S}/twin",f"{S}/twin_l2"
if os.path.exists(dst): shutil.rmtree(dst)
shutil.copytree(src,dst,ignore=shutil.ignore_patterns("*.npz","_twin_info*"))
t=json.load(open(f"{src}/task.json")); ch=t["success"]["checks"]
assert len(ch)==1 and ch[0]["measure"]=="containment" and ch[0]["args"]=={"a":"gather_bundle","b":"packing_sleeve"}, ch
c=dict(ch[0]); c["level2_fixer1q"]=("moved from Level 1: held clause. In the clip (t=29.96 s) the left hand holds the sleeve upright in the air and the "
  "right hand holds the bundle partly inserted; final_state: 'The sleeve and bundle remain held'. No resting partially-inserted state exists. "
  "Coordinator ruling 2026-11-13 + user rule: held clauses go to Level 2")
t["success"]["checks"]=[]
t.setdefault("level2_checks_fixer2",[]).append({"predicate":"held_inserted","clause":t["final_state"][1],"check":c,
  "note":"certified at Level 2 (bundle >= 15 % inside the sleeve while held, hold 0.5 s), never dropped or weakened; fixer1q 2026-11-13"})
t.setdefault("native_coverage_fixer2",{})[t["final_state"][1]]="Level 2: level2_checks_fixer2[held_inserted] (containment gather_bundle in packing_sleeve >= 0.15, hold 0.5 s)"
t["level1_not_applicable_fixer1q"]="no Level-1 checks remain: the only check belongs to a held clause (Level 2). Existing class l1_not_applicable."
json.dump(t,open(f"{dst}/task.json","w"),indent=2)
print("TWIN_L2 ok", len(ch),"->",len(t["success"]["checks"]))
