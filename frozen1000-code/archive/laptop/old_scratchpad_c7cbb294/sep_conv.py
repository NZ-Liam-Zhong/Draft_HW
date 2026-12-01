"""sep_conv.py STAGED : separated_from(a, b) = a is not in b's STACK (fixer2b). b's stack = b plus every body linked to it
by the task's OnTop checks (transitively). For each member m: a's origin NOT in m's top region and m's origin NOT in a's
top region (noton_conv's region: collision footprint in the body frame, from its top surface to 60 mm above).
So a stands as its own stack: neither on nor under b's stack."""
import json, sys
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
S = Path(sys.argv[1]); t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache(); B = t["native_object_bindings"]
bp = lambda n: (B[n].get("body_paths") or [B[n].get("asset_root")])[0]
def top_region(n):
    p0 = bp(n); M = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(p0))); P = []
    for p in Usd.PrimRange(st.GetPrimAtPath(p0)):
        if p.IsA(UsdGeom.Mesh) and p.HasAPI(UsdPhysics.CollisionAPI):
            V = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); W = (np.c_[V, np.ones(len(V))] @ np.array(xc.GetLocalToWorldTransform(p)))[:, :3]
            P.append((W - M[3, :3]) @ np.linalg.inv(M[:3, :3]))
    L = np.vstack(P); lo, hi = L.min(0), L.max(0)
    return {"frame": p0, "xy_ranges": [round(float(lo[0]), 4), round(float(lo[1]), 4), round(float(hi[0]), 4), round(float(hi[1]), 4)],
            "z_range": [round(float(hi[2]) - 0.005, 4), round(float(hi[2]) + 0.06, 4)], "convention": "offsets in the support BODY frame (frame pose applied)"}
links = [tuple(c["pred_args"]) for c in tr["success"]["checks"] if c.get("predicate") == "OnTop" and c.get("pred_args")]
tr["success"]["checks"] = [c for c in tr["success"]["checks"] if not c.get("sep_fixer2b")]
cov = tr.setdefault("native_coverage_fixer2", {})
for v in t["success_conditions"].get("voter_checked_clauses", []):
    if v["predicate"] != "separated_from": continue
    a, b = v["source_literal"]["subject"], v["source_literal"]["object"]
    stack = {b}; ch = True
    while ch:
        ch = False
        for x, y in links:
            if (x in stack) ^ (y in stack) and a not in (x, y): stack |= {x, y}; ch = True
    n = 0
    for m in sorted(stack):
        for s, sup in ((a, m), (m, a)):
            tr["success"]["checks"].append({"measure": "containment", "args": {"a": bp(s), "b": top_region(sup)}, "op": "<=", "value": 0.0, "hold_s": 1.0,
                "sep_fixer2b": True, "predicate": "separated_from", "pred_args": [a, b], "source": f"fixer2b: separated_from({a},{b}) -> {s} not on {sup} ({b}'s stack: {sorted(stack)})"}); n += 1
    cov[f"separated_from({a},{b})"] = f"{n} not-on checks: {a} neither on nor under any member of {b}'s stack {sorted(stack)}"
    print(a, b, sorted(stack), n)
(S / "doab/task_rss.json").write_text(json.dumps(tr, indent=1))
