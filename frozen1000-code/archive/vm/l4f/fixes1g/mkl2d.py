# fixer1n: twin_l2 with ONE flap-seal distance check (measure distance, a == b == BAG) moved unchanged to level2_checks_fixer2[seal_closed]
# usage: mkl2d.py SID BAG CLAUSE_INDEX
import json,shutil,sys,os
S,bag,ci=sys.argv[1],sys.argv[2],int(sys.argv[3])
src,dst=f"{S}/twin",f"{S}/twin_l2"
if os.path.exists(dst): shutil.rmtree(dst)
shutil.copytree(src,dst,ignore=shutil.ignore_patterns("*.npz","_twin_info*"))
t=json.load(open(f"{src}/task.json")); clause=t["final_state"][ci]
ch=t["success"]["checks"]
mv=[c for c in ch if c.get("measure")=="distance" and (c.get("args") or {}).get("a")==bag and (c.get("args") or {}).get("b")==bag]
assert len(mv)==1, mv
t["success"]["checks"]=[c for c in ch if c is not mv[0]]
c=dict(mv[0]); c["level2_fixer1n"]=("moved from Level 1: the sealing flap does not stay folded over its landing band in Isaac (flap-seal closure); "
  "user ruling 2026-11-13: a seal that won't close goes to Level 2")
t.setdefault("level2_checks_fixer2",[]).append({"predicate":"seal_closed","clause":clause,"check":c,
  "note":"certified at Level 2 (flap held over its landing band for 1 s), never dropped; user bag ruling 2026-11-13, fixer1n 2026-11-13"})
t.setdefault("native_coverage_fixer2",{})[clause]="Level 2: level2_checks_fixer2[seal_closed] (distance(flap set, landing set) as authored, hold 1 s)"
json.dump(t,open(f"{dst}/task.json","w"),indent=2)
print("TWIN_L2",S[:40],len(ch),"->",len(t["success"]["checks"]),"clause:",clause)
