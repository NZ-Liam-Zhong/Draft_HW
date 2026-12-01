"""near2.py stage seal: each strip box vs every non-seal collider body (rigid OBB SAT for cubes, centre distance for others)
and vs every deformable mesh point (distance from box surface)."""
import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); seal = sys.argv[2]; cache = UsdGeom.XformCache(0)
def box(c):
    M = np.array(cache.GetLocalToWorldTransform(c)).T; A = M[:3, :3]; h = np.linalg.norm(A, axis=0)
    if isinstance(UsdGeom.Cube(c).GetSizeAttr().Get(), float): h = h * UsdGeom.Cube(c).GetSizeAttr().Get() / 2
    return M[:3, 3], A / h * (1 if True else 1), h
def pt_box_dist(P, c, R, h):
    L = (P - c) @ R; q = np.abs(L) - h; out = np.linalg.norm(np.maximum(q, 0), axis=1); inside = np.minimum(q.max(1), 0)
    return out + inside
strips = [p for p in st.GetPrimAtPath(f"/root/Mechanisms/{seal}").GetChildren() if p.HasAPI(UsdPhysics.RigidBodyAPI)]
defs = [p for p in st.Traverse() if "OmniPhysicsDeformableBodyAPI" in p.GetAppliedSchemas() and p.GetAttribute("points")]
cubes = [p for p in st.Traverse() if p.IsA(UsdGeom.Cube) and p.HasAPI(UsdPhysics.CollisionAPI) and "/Mechanisms/" not in str(p.GetPath())]
others = [p for p in st.Traverse() if p.HasAPI(UsdPhysics.CollisionAPI) and not p.IsA(UsdGeom.Cube) and "/Mechanisms/" not in str(p.GetPath()) and p not in defs]
for s in strips:
    c, R, h = box(s.GetChild("collider")); res = []
    for d in defs:
        P = np.array(d.GetAttribute("points").Get()); m = pt_box_dist(P, c, R, h).min()
        if m < 3e-3: res.append(f"{d.GetName()}:{m*1e3:+.2f}")
    for q in cubes:
        cq, Rq, hq = box(q); corners = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * h @ R.T + c
        m = pt_box_dist(corners, cq, Rq, hq).min()
        if m < 3e-3: res.append(f"cube {q.GetPath()}:{m*1e3:+.2f}")
    near = []
    for q in others:
        cq = np.array(cache.GetLocalToWorldTransform(q).ExtractTranslation()); dd = np.linalg.norm(cq - c)
        if dd < 0.02: near.append(f"{str(q.GetPath())[6:]}@{dd*1e3:.0f}")
    print(s.GetName(), " ".join(res), "| ctr<20mm:", " ".join(near[:6]))
