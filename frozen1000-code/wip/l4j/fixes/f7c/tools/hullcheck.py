"""fx7c: packed goal film points vs the TRUE convex hull of each item's collider mesh (what PhysX collides with), and
vs the item's collider OBB (what the evaluator's _film_inside_item uses). usage: python hullcheck.py BUNDLE PACKDIR item:bag ..."""
import json, sys
import numpy as np
from pathlib import Path
from pxr import Usd, UsdGeom
from scipy.spatial import ConvexHull
bundle, pack = Path(sys.argv[1]), Path(sys.argv[2])
g = json.loads((pack / ("goal.json" if (pack / "goal.json").exists() else "goal_GATE_FAILED.json")).read_text())
st = Usd.Stage.Open(str(bundle / "scene.usda"))
def qm(q):  # xyzw
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
poses = g.get("poses") or g.get("object_poses") or {}
for pair in sys.argv[3:]:
    item, bag = pair.split(":")
    body = st.GetPrimAtPath(f"/root/Objects/{item}")
    pts_local = []
    for p in Usd.PrimRange(body):
        if p.IsA(UsdGeom.Mesh):
            m = UsdGeom.Mesh(p); P = np.array(m.GetPointsAttr().Get(), float)
            xf = UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0); bx = UsdGeom.Xformable(body).ComputeLocalToWorldTransform(0)
            rel = xf * bx.GetInverse()
            pts_local.append(np.array([list(rel.Transform(tuple(v))) for v in P]))
    H = np.concatenate(pts_local); hull = ConvexHull(H); eq = hull.equations
    lo, hi = H.min(0), H.max(0)
    pz = poses.get(item); 
    if isinstance(pz, dict): pos, q = np.array(pz.get("pos") or pz.get("p")), np.array(pz.get("quat_xyzw") or pz.get("q"))
    else: pos, q = np.array(pz[:3]), np.array(pz[3:7])
    F = np.load(pack / f"{bag}_points.npy")
    L = (F - pos) @ qm(q)
    d_hull = -(L @ eq[:, :3].T + eq[:, 3]).max(axis=1)
    d_obb = np.min(np.minimum(L - lo, hi - L), axis=1)
    print(json.dumps({"item": item, "bag": bag, "hull_inside_gt0": int((d_hull > 0).sum()), "hull_inside_gt1mm": int((d_hull > 1e-3).sum()),
                      "hull_max_depth_mm": round(1000 * float(d_hull.max()), 2), "obb_inside_gt1mm": int((d_obb > 1e-3).sum()),
                      "obb_but_not_hull": int(((d_obb > 1e-3) & (d_hull <= 0)).sum())}))
