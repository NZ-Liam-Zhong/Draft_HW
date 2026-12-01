"""ctr_conv.py STAGED [FRACTION=0.3333] : on_center_of(a, support) = a's origin in the CENTRAL part of the support's top
(fixer2b): the middle FRACTION of its collision footprint along each body axis, from its top surface to 60 mm above."""
import json, sys
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
S = Path(sys.argv[1]); f = float(sys.argv[2]) if len(sys.argv) > 2 else 1 / 3
t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache(); B = t["native_object_bindings"]
bp = lambda n: (B[n].get("body_paths") or [B[n].get("asset_root")])[0]
tr["success"]["checks"] = [c for c in tr["success"]["checks"] if not c.get("ctr_fixer2b")]; cov = tr.setdefault("native_coverage_fixer2", {})
for v in t["success_conditions"].get("voter_checked_clauses", []):
    if v["predicate"] != "on_center_of": continue
    a, s = v["source_literal"]["subject"], v["source_literal"]["object"]
    p0 = bp(s); M = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(p0))); P = []
    for p in Usd.PrimRange(st.GetPrimAtPath(p0)):
        if p.IsA(UsdGeom.Mesh) and p.HasAPI(UsdPhysics.CollisionAPI):
            V = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); W = (np.c_[V, np.ones(len(V))] @ np.array(xc.GetLocalToWorldTransform(p)))[:, :3]
            P.append((W - M[3, :3]) @ np.linalg.inv(M[:3, :3]))
    L = np.vstack(P); lo, hi = L.min(0), L.max(0); c = (lo + hi) / 2; h = (hi - lo) * f / 2
    reg = {"frame": p0, "xy_ranges": [round(float(c[0] - h[0]), 4), round(float(c[1] - h[1]), 4), round(float(c[0] + h[0]), 4), round(float(c[1] + h[1]), 4)],
           "z_range": [round(float(hi[2]) - 0.005, 4), round(float(hi[2]) + 0.06, 4)], "convention": "offsets in the support BODY frame (frame pose applied)"}
    tr["success"]["checks"].append({"measure": "containment", "args": {"a": bp(a), "b": reg}, "op": ">=", "value": 1.0, "hold_s": 1.0, "ctr_fixer2b": True,
        "predicate": "on_center_of", "pred_args": [a, s], "source": f"fixer2b: on_center_of -> origin in the middle {f:.2f} of {s}'s top footprint (each axis), top to +60 mm"})
    cov[f"on_center_of({a},{s})"] = f"containment check: central {f:.2f} x {f:.2f} of the support top"
    print(a, s, reg, "footprint", np.round(hi - lo, 3))
(S / "doab/task_rss.json").write_text(json.dumps(tr, indent=1))
