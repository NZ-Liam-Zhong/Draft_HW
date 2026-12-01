import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
# waabb.py SCENE asset... : world AABB of collision meshes + kinematic/rigid flags
st = Usd.Stage.Open(sys.argv[1]); xc = UsdGeom.XformCache()
for a in sys.argv[2:]:
    p = st.GetPrimAtPath(f"/World/{a}/authored/base_link"); V=[]
    rb = UsdPhysics.RigidBodyAPI(p) if p.HasAPI(UsdPhysics.RigidBodyAPI) else None
    kin = rb.GetKinematicEnabledAttr().Get() if rb else None
    for q in Usd.PrimRange(p):
        if not q.IsA(UsdGeom.Mesh): continue
        if not q.HasAPI(UsdPhysics.CollisionAPI): continue
        P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); M=np.array(xc.GetLocalToWorldTransform(q))
        V.append((np.c_[P, np.ones(len(P))] @ M)[:, :3])
    if not V: print(a,"no collision mesh", rb is not None, kin); continue
    V=np.vstack(V); print(a, "rigid", rb is not None, "kin", kin, "min", V.min(0).round(4), "max", V.max(0).round(4))
