"""top.py SCENE BODY [band] : world-frame collision points of BODY: top/bottom band stats and origin"""
import sys, numpy as np
from pxr import Usd, UsdGeom, Gf
st = Usd.Stage.Open(sys.argv[1]); xc = UsdGeom.XformCache(); b = st.GetPrimAtPath(sys.argv[2]); band = float(sys.argv[3]) if len(sys.argv) > 3 else 0.004
P = []
for p in Usd.PrimRange(b):
    m = p.GetMetadata("apiSchemas")
    if p.IsA(UsdGeom.Mesh) and m and "PhysicsCollisionAPI" in m.GetAddedOrExplicitItems():
        M = xc.GetLocalToWorldTransform(p); P += [list(M.Transform(Gf.Vec3d(*v))) for v in UsdGeom.Mesh(p).GetPointsAttr().Get()]
P = np.array(P); o = xc.GetLocalToWorldTransform(b).ExtractTranslation()
print("origin", np.round(o, 4), "bbox", P.min(0).round(4), P.max(0).round(4), "bbox centre", ((P.min(0) + P.max(0)) / 2).round(4))
for nm, sel in (("top", P[:, 2] > P[:, 2].max() - band), ("bottom", P[:, 2] < P[:, 2].min() + band)):
    Q = P[sel]; print(nm, len(Q), "xy", Q[:, :2].min(0).round(4), Q[:, :2].max(0).round(4), "centre", ((Q[:, :2].min(0) + Q[:, :2].max(0)) / 2).round(4))
zs = np.round(P[:, 2], 3); u, c = np.unique(zs, return_counts=True); idx = np.argsort(-c)[:6]; print("common z", list(zip(u[idx], c[idx])))
