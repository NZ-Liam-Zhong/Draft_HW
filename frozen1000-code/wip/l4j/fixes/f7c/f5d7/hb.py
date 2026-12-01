import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); h = st.GetPrimAtPath("/root/Robots/Device/housing")
inv = UsdGeom.Xformable(h).ComputeLocalToWorldTransform(0).GetInverse()
for p in Usd.PrimRange(h):
    if p.HasAPI(UsdPhysics.CollisionAPI):
        r = UsdGeom.Imageable(p).ComputeWorldBound(0, "default"); r.Transform(inv); a = r.ComputeAlignedRange()
        print(p.GetName(), p.GetTypeName(), p.GetAttribute("physics:approximation").Get(), "lo", [round(x*1e3,2) for x in a.GetMin()], "hi", [round(x*1e3,2) for x in a.GetMax()],
              "rest", p.GetAttribute("physxCollision:restOffset").Get())
att = st.GetPrimAtPath("/root/Deformables/adhesive_label_bonded_housing_attachment")
L = np.array(att.GetAttribute("omniphysics:localPositionsSrc1").Get())
print("anchors", len(L), "z mm min/max", round(L[:,2].min()*1e3,3), round(L[:,2].max()*1e3,3), "x", round(L[:,0].min()*1e3,1), round(L[:,0].max()*1e3,1), "y", round(L[:,1].min()*1e3,1), round(L[:,1].max()*1e3,1))
