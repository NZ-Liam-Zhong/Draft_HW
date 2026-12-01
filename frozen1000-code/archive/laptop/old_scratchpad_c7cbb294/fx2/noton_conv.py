"""noton_conv.py STAGED : measured conversion of cleared_from / not_on_top voters (fixer2). Each subject's origin must
NOT be in the support's top region (its collision footprint in its body frame, from its top surface to 60 mm above).
Also handles held_by as a recorded Level 2 hold check (never dropped)."""
import json, sys
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
S = Path(sys.argv[1]); extra_supports = sys.argv[2:]   # extra not_on supports (name) for every subject, e.g. room_floor
t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache(); B = t["native_object_bindings"]
def bodypath(n): return (B[n].get("body_paths") or [B[n].get("asset_root")])[0]
def top_region(n):
    bp = bodypath(n); M = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(bp))); P = []
    for p in Usd.PrimRange(st.GetPrimAtPath(bp)):
        if p.IsA(UsdGeom.Mesh) and (p.HasAPI(UsdPhysics.CollisionAPI) or B[n].get("source_physics_type") == "cloth"):
            V = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); W = (np.c_[V, np.ones(len(V))] @ np.array(xc.GetLocalToWorldTransform(p)))[:, :3]
            P.append((W - M[3, :3]) @ np.linalg.inv(M[:3, :3]))
    L = np.vstack(P); lo, hi = L.min(0), L.max(0)
    return {"frame": bp, "xy_ranges": [round(float(lo[0]), 4), round(float(lo[1]), 4), round(float(hi[0]), 4), round(float(hi[1]), 4)],
            "z_range": [round(float(hi[2]) - 0.005, 4), round(float(hi[2]) + 0.06, 4)], "convention": "offsets in the support BODY frame (frame pose applied)"}
tr["success"]["checks"] = [c for c in tr["success"]["checks"] if not c.get("noton_fixer2")]
cov = tr.setdefault("native_coverage_fixer2", {}); l2 = tr.setdefault("level2_checks_fixer2", [])
pairs = []
for v in t["success_conditions"].get("voter_checked_clauses", []):
    lit = v.get("source_literal") or {}; pr = v["predicate"]
    subs = v.get("native_object_ids") or [lit.get("subject")]
    subs = [s for s in subs if s in B and s != lit.get("object")]
    if pr in ("cleared_from", "not_on_top", "not_on", "removed_from"):
        for s in subs: pairs.append((pr, s, lit.get("object")))
    elif pr == "held_by":
        for s in subs:
            l2.append({"predicate": "held_by", "args": [s, lit.get("object")], "kind": "hold", "note": "Level 2 hold check (operator holds it), never dropped"})
            cov[f"held_by({s},{lit.get('object')})"] = "Level 2 hold check (recorded in level2_checks_fixer2)"
subjects = sorted({s for _, s, _ in pairs})
for s in subjects:
    for sup in extra_supports: pairs.append(("not_on", s, sup))
regs = {}
for pr, s, sup in pairs:
    if sup not in regs: regs[sup] = top_region(sup)
    tr["success"]["checks"].append({"measure": "containment", "args": {"a": bodypath(s), "b": regs[sup]}, "op": "<=", "value": 0.0, "hold_s": 1.0, "noton_fixer2": True,
        "predicate": pr, "pred_args": [s, sup], "source": f"fixer2: {pr}({s},{sup}) measured: origin not in {sup}'s top region (footprint, top to +60 mm)"})
    cov[f"{pr}({s},{sup})"] = "containment check (== 0)"
(S / "doab/task_rss.json").write_text(json.dumps(tr, indent=1)); print(len(pairs), "not-on checks;", len(l2), "L2 holds; supports", list(regs))
