import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1])
for path in ["/root/Deformables/metal_pins", "/root/Deformables/pins_0_1"]:
    p = st.GetPrimAtPath(path)
    print(path, p.GetTypeName())
    q = np.array(p.GetAttribute("points").Get())
    xf = UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)
    M = np.array(xf).T; q = q[::10] @ M[:3,:3].T + M[:3,3]
    print("  n", len(q)*10, "z p1/50/99", np.percentile(q[:,2],[1,50,99]).round(4), "xy mean", q[:,:2].mean(0).round(3))
for p in st.Traverse():
    n = p.GetName()
    if n in ("wooden_box", "box_0_1") and p.GetTypeName() == "Xform":
        xf = UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)
        print(p.GetPath(), "origin", np.array(xf.ExtractTranslation()).round(4), "rigid", p.HasAPI(__import__("pxr").UsdPhysics.RigidBodyAPI))
