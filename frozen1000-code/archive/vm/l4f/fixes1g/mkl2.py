# fixer1n: twin_l2 = twin with seal mechanism_state checks moved (unchanged) to level2_checks_fixer2[<predicate>];
# goal_noseal.json = the reference goal without those seals forced closed (the L1 goal leaves the Level-2 seal as exported)
# usage: mkl2.py SID PREDICATE CLAUSE_INDEX seal1[,seal2...]
import json,shutil,sys,os
S,pred,ci,seals=sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[4].split(",")
src,dst=f"{S}/twin",f"{S}/twin_l2"
if os.path.exists(dst): shutil.rmtree(dst)
shutil.copytree(src,dst,ignore=shutil.ignore_patterns("*.npz","_twin_info*"))
t=json.load(open(f"{src}/task.json")); clause=t["final_state"][ci]
ch=t["success"]["checks"]
mv=[c for c in ch if c.get("measure")=="mechanism_state" and (c.get("args") or {}).get("a") in seals]
assert len(mv)==len(seals), mv
t["success"]["checks"]=[c for c in ch if not any(c is m for m in mv)]
why={"seal_closed":"the seal does not close in Isaac with the real film at the goal; user ruling 2026-11-13: a seal that won't close goes to Level 2",
     "held_closed":"held clause (the operator still holds the sleeve while pressing its mouth closed); user ruling 2026-11-13: held clauses and seals that won't close go to Level 2"}[pred]
for m in mv:
    c=dict(m); c["level2_fixer1n"]="moved from Level 1: "+why
    t.setdefault("level2_checks_fixer2",[]).append({"predicate":pred,"clause":clause,"check":c,
        "note":f"certified at Level 2 ({m['args']['a']} closed and held for 1 s), never dropped; user bag ruling 2026-11-13, fixer1n 2026-11-13"})
t.setdefault("native_coverage_fixer2",{})[clause]=f"Level 2: level2_checks_fixer2[{pred}] (mechanism_state {', '.join(seals)} == closed, hold 1 s); the clause's other checks stay at Level 1"
json.dump(t,open(f"{dst}/task.json","w"),indent=2)
g=json.load(open(f"{S}/ref_doab/goal.json"))
g["mechanisms"]={k:v for k,v in (g.get("mechanisms") or {}).items() if k not in seals}
g["_fixer1n"]=f"reference goal; seals {seals} not forced closed (their check is at Level 2)"
json.dump(g,open(f"{S}/ref_doab/goal_noseal.json","w"),indent=1)
print("TWIN_L2",S[:40],len(ch),"->",len(t["success"]["checks"]),"goal mech",g["mechanisms"])
