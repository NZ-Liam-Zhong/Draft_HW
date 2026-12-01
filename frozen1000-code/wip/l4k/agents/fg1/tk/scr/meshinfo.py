import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); pat = sys.argv[2]
for p in st.Traverse():
    if p.IsA(UsdGeom.Mesh) and pat in p.GetName() and str(p.GetPath()).startswith("/root/Deformables/"):
        P = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); a = p.GetAttribute("omniphysics:restShapePoints")
        R = np.array(a.Get()) if a and a.Get() is not None else None
        X = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0))
        print(p.GetPath(), len(P), None if R is None else len(R), "xform_t", X[3,:3].round(4), "rest_bbox", None if R is None else (R.max(0)-R.min(0)).round(4))
