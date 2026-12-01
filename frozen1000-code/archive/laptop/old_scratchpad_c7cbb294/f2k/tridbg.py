import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); xc = UsdGeom.XformCache(); a = sys.argv[2]
p = st.GetPrimAtPath(f"/World/{a}/authored/base_link"); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p)))
for q in Usd.PrimRange(p):
    if not q.IsA(UsdGeom.Mesh): continue
    hc = q.HasAPI(UsdPhysics.CollisionAPI); en = UsdPhysics.CollisionAPI(q).GetCollisionEnabledAttr().Get() if hc else None
    ap = UsdPhysics.MeshCollisionAPI(q).GetApproximationAttr().Get() if q.HasAPI(UsdPhysics.MeshCollisionAPI) else None
    P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); L = (np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3]
    c = np.array(UsdGeom.Mesh(q).GetFaceVertexCountsAttr().Get())
    print(q.GetPath(), "coll", hc, en, ap, "pts", len(P), "faces", len(c), "min", L.min(0).round(4), "max", L.max(0).round(4))
if len(sys.argv) > 4:
    x0, x1 = float(sys.argv[3]), float(sys.argv[4])
    q = st.GetPrimAtPath(f"/World/{a}/authored/base_link/collision_0"); m = UsdGeom.Mesh(q)
    P = np.array(m.GetPointsAttr().Get()); L = (np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3]
    c = np.array(m.GetFaceVertexCountsAttr().Get()); idx = np.array(m.GetFaceVertexIndicesAttr().Get()); o = 0
    for n in c:
        f = idx[o:o + n]; o += n; T = L[f]
        if T[:, 0].max() < x0 or T[:, 0].min() > x1: continue
        nn = np.cross(T[1] - T[0], T[2] - T[0]); nn /= np.linalg.norm(nn) + 1e-12
        if abs(nn[2]) > 0.5: print("tri n", nn.round(3), "x", T[:, 0].min().round(4), T[:, 0].max().round(4), "y", T[:, 1].min().round(4), T[:, 1].max().round(4), "z", T[:, 2].min().round(4), T[:, 2].max().round(4))
