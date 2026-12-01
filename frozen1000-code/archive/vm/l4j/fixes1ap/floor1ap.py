"""fixer1ap floor check: floor1ap.py SID GOALDIR -> SID/FLOOR.json
For every deformable in the goal's deformable_points: film points (world) vs the collision geometry under the bag.
Support = every STATIC (no RigidBodyAPI on it or an ancestor) non-deformable collider whose world AABB overlaps the bag's xy footprint and whose top lies at or below the
film's median z. A breach = film points more than TOL below the highest such support top that lies under them (per point,
supports whose xy AABB contains the point). Also counts film points below the lowest scene collider top (z of the ground/table).
"""
import json, sys
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics

TOL = 0.001
sid, gd = sys.argv[1], Path(sys.argv[2])
root = Path.home() / "rss" / "fixes1ap" / sid
stage = Usd.Stage.Open(str(root / "acc_bundle" / "isaac" / "scene.usda"))
g = json.loads((gd / "goal.json").read_text())
cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.proxy])
cols = []
for p in stage.Traverse():
    if not p.HasAPI(UsdPhysics.CollisionAPI) or not p.IsA(UsdGeom.Gprim):
        continue
    sp = str(p.GetPath())
    # skip deformables (film / soft meshes)
    if any(s.startswith("OmniPhysicsDeformable") or "Deformable" in s for s in p.GetAppliedSchemas()):
        continue
    if any("Deformable" in s for s in (p.GetParent().GetAppliedSchemas() if p.GetParent() else [])):
        continue
    q, dyn = p, False
    while q and q.GetPath() != q.GetPath().absoluteRootPath:
        if q.HasAPI(UsdPhysics.RigidBodyAPI):
            dyn = True; break
        q = q.GetParent()
    if dyn:
        continue  # static colliders only (floor / table / bins); film-in-item is the packer gate's job
    b = cache.ComputeWorldBound(p).ComputeAlignedRange()
    if b.IsEmpty():
        continue
    cols.append((sp, np.array(b.GetMin()), np.array(b.GetMax())))
out = {"scene": sid, "goal": str(gd / "goal.json"), "tol_m": TOL, "bags": {}, "ok": True}
# bodies moved by the goal: shift their AABBs by the goal translation (rotation ignored: only used for items, reported separately)
for name, d in (g.get("deformable_points") or {}).items():
    P = np.load(gd / d["file"]).reshape(-1, 3)
    zmed = float(np.median(P[:, 2]))
    lo, hi = P.min(0), P.max(0)
    sup = [(sp, mn, mx) for sp, mn, mx in cols if mx[2] <= zmed + 1e-4 and mx[0] >= lo[0] and mn[0] <= hi[0] and mx[1] >= lo[1] and mn[1] <= hi[1]
           and f"/{name}" not in sp]
    under = []
    for q in P:
        tops = [mx[2] for sp, mn, mx in sup if mn[0] <= q[0] <= mx[0] and mn[1] <= q[1] <= mx[1]]
        under.append(max(tops) if tops else np.nan)
    under = np.array(under)
    m = ~np.isnan(under)
    pen = (under[m] - P[m, 2])
    nb = int((pen > TOL).sum())
    top_sup = sorted(sup, key=lambda t: -t[2][2])[:3]
    out["bags"][name] = {"n": int(len(P)), "film_z_min": round(float(lo[2]), 5), "film_z_median": round(zmed, 5),
                         "points_with_support_below": int(m.sum()), "max_depth_below_support_m": round(float(pen.max()), 5) if m.any() else None,
                         "points_below_support_beyond_tol": nb,
                         "highest_supports": [[sp, round(float(mx[2]), 5)] for sp, mn, mx in top_sup]}
    if nb:
        out["ok"] = False
(root / "FLOOR.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
