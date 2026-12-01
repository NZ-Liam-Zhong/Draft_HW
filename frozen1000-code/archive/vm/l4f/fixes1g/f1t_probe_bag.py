import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1])
for p in st.Traverse():
    if p.GetTypeName() == "Mesh" and "plastic_bag" in str(p.GetPath()):
        m = UsdGeom.Mesh(p); P = np.asarray(m.GetPointsAttr().Get())
        attrs = [a.GetName() for a in p.GetAttributes() if "rest" in a.GetName().lower() or "physx" in a.GetName().lower()][:30]
        print(p.GetPath(), len(P), "ptp", np.ptp(P, 0).round(4), "fv", len(m.GetFaceVertexCountsAttr().Get()))
        print("  attrs", attrs)
        xf = UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0); print("  xf row3", list(xf.GetRow(3)))
        R = p.GetAttribute("omniphysics:restPoints") or p.GetAttribute("physxDeformable:restPoints")
        if R and R.Get() is not None:
            Rp = np.asarray(R.Get()); print("  rest", len(Rp), np.ptp(Rp, 0).round(4))
