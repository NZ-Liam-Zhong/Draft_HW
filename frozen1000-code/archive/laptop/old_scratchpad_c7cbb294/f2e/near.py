"""near.py SCENE xmin xmax ymin ymax zmin zmax : collider points of any prim inside the world box, per top-level asset"""
import sys, numpy as np
from pxr import Usd, UsdGeom, Gf
st = Usd.Stage.Open(sys.argv[1]); xc = UsdGeom.XformCache(); lo = np.array(list(map(float, sys.argv[2:8:2]))); hi = np.array(list(map(float, sys.argv[3:8:2])))
for p in st.Traverse():
    m = p.GetMetadata("apiSchemas")
    if not (p.IsA(UsdGeom.Mesh) and m and "PhysicsCollisionAPI" in m.GetAddedOrExplicitItems()): continue
    if not UsdGeom.Mesh(p).GetPointsAttr().Get(): print("NOPTS", p.GetPath(), p.GetMetadata("references") is not None); continue
    M = xc.GetLocalToWorldTransform(p); P = np.array([list(M.Transform(Gf.Vec3d(*v))) for v in UsdGeom.Mesh(p).GetPointsAttr().Get()])
    Q = P[np.all((P > lo) & (P < hi), 1)]
    if len(Q): print(str(p.GetPath())[:60], len(Q), Q.min(0).round(4), Q.max(0).round(4))
