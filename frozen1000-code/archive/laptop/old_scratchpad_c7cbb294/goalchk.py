import json, sys
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics, Gf
S = sys.argv[1]; G = json.load(open(sys.argv[2]))["poses"]
st = Usd.Stage.Open(S + "/scene.usda"); xc = UsdGeom.XformCache()
for bp, ps in list(G.items())[:4]:
    p = st.GetPrimAtPath(bp); M = np.array(xc.GetLocalToWorldTransform(p)); Rr = M[:3, :3] / np.linalg.norm(M[:3, :3], axis=1, keepdims=True)
    V = []
    for q in Usd.PrimRange(p):
        if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI):
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); V.append((np.c_[P, np.ones(len(P))] @ np.array(xc.GetLocalToWorldTransform(q)))[:, :3])
    V = np.vstack(V); L = (V - M[3, :3]) @ np.linalg.inv(Rr)
    q = Gf.Quatd(ps[6], Gf.Vec3d(*ps[3:6])); Rg = np.array(Gf.Matrix3d(q))   # row-vector rotation
    Wg = L @ Rg + np.array(ps[:3]); ext = Wg.max(0) - Wg.min(0)
    print(bp.split("/")[2], "goal world extent", ext.round(3), "zmin", round(Wg[:, 2].min(), 4), "centre", Wg.mean(0).round(3))
