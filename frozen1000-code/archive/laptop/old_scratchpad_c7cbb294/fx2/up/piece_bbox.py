import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); c = UsdGeom.XformCache()
for root in sys.argv[2:]:
    for p in Usd.PrimRange(st.GetPrimAtPath(root)):
        if p.IsA(UsdGeom.Mesh):
            P = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); W = (np.c_[P, np.ones(len(P))] @ np.array(c.GetLocalToWorldTransform(p)))[:, :3]
            print(str(p.GetPath())[-60:], len(P), W.min(0).round(4), W.max(0).round(4))
