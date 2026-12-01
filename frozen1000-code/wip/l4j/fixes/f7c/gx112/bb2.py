import sys
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1])
for root in ("/root/Objects/tool", "/root/Static/concrete_floor"):
    for p in Usd.PrimRange(st.GetPrimAtPath(root)):
        if p.IsA(UsdGeom.Gprim):
            a = UsdGeom.Imageable(p).ComputeWorldBound(0, "default").ComputeAlignedRange()
            print(p.GetPath(), "world lo", [round(x*1000,2) for x in a.GetMin()], "hi", [round(x*1000,2) for x in a.GetMax()],
                  "rest", p.GetAttribute("physxCollision:restOffset").Get(), "contact", p.GetAttribute("physxCollision:contactOffset").Get())
