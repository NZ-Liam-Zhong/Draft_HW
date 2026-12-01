"""ring_conv.py STAGED : GX011078 inserted_in_ring -> measured: containment of each container's origin in ANY ring holder
(region list, max) + upright. Each ring holder region (rack body frame): a square inscribed in the ring's inner hole
(half = 0.7 x inner radius), z from ring top - 60 mm to ring top (seated in the ring, origin below its top). (fixer2)"""
import json, math, sys
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom
S = Path(sys.argv[1]); t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache(); B = t["native_object_bindings"]
rack = B["yellow_ring_rack"]["body_paths"][0]; M = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(rack))); Minv = np.linalg.inv(M)
rings = []
for p in Usd.PrimRange(st.GetPrimAtPath(rack)):
    if p.IsA(UsdGeom.Mesh) and "Torus" in p.GetName():
        P = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); L = (np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(p)) @ Minv))[:, :3]
        lo, hi = L.min(0), L.max(0); c = (lo + hi) / 2; R = float((hi[0] - lo[0]) / 2); tube = float((hi[2] - lo[2]) / 2); rin = R - 2 * tube
        h = 0.7 * rin
        rings.append({"name": p.GetName(), "frame": rack, "xy_ranges": [round(c[0] - h, 4), round(c[1] - h, 4), round(c[0] + h, 4), round(c[1] + h, 4)],
                      "z_range": [round(hi[2] - 0.06, 4), round(hi[2], 4)], "convention": "offsets in the rack BODY frame (frame pose applied)"})
rings.sort(key=lambda r: (r["z_range"][1], r["xy_ranges"][0]))
tr["success"]["checks"] = [c for c in tr["success"]["checks"] if not c.get("ring_fixer2")]
cov = tr.setdefault("native_coverage_fixer2", {})
for v in t["success_conditions"]["voter_checked_clauses"]:
    if v["predicate"] != "inserted_in_ring": continue
    a = (v.get("source_literal") or {}).get("subject"); bp = B[a]["body_paths"][0]
    tr["success"]["checks"].append({"measure": "containment", "args": {"a": bp, "b": {"any_of": [{k: r[k] for k in ("frame", "xy_ranges", "z_range", "convention")} for r in rings]}},
        "op": ">=", "value": 1.0, "hold_s": 1.0, "ring_fixer2": True, "predicate": "inserted_in_ring", "pred_args": [a, "yellow_ring_rack"],
        "source": "fixer2: seated in any of the rack's 48 ring holders (origin inside a ring's inner square, at most 60 mm below its top); region list, value = max (evaluator any_of)"})
    tr["success"]["checks"].append({"measure": "upright", "args": {"a": bp}, "op": ">=", "value": 0.98, "hold_s": 1.0, "ring_fixer2": True, "predicate": "inserted_in_ring", "pred_args": [a],
        "source": "fixer2: a container seated in a ring stands within ~11 deg of vertical"})
    cov[f"inserted_in_ring({a},yellow_ring_rack)"] = "containment over any of 48 ring regions + upright check"
tr["ring_regions_fixer2"] = rings
(S / "doab/task_rss.json").write_text(json.dumps(tr, indent=1)); print(len(rings), "rings;", len(tr["success"]["checks"]), "checks; e.g.", rings[0])
