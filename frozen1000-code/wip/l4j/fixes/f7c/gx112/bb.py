# bb.py USDA : local z-extent of each collider mesh/cube under the frame + backing
import sys
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1])
for root in ("/root/Robots/frame/frame", "/root/Robots/frame/bottom_near", "/root/Robots/frame/bottom_left", "/root/Objects/bottom_tape_backing"):
    body = st.GetPrimAtPath(root)
    bt = UsdGeom.Xformable(body).ComputeLocalToWorldTransform(0).GetInverse()
    for p in Usd.PrimRange(body):
        if p.IsA(UsdGeom.Mesh) or p.IsA(UsdGeom.Cube):
            b = UsdGeom.Imageable(p).ComputeWorldBound(0, "default").ComputeAlignedRange()
            # body-local box
            r = UsdGeom.Imageable(p).ComputeWorldBound(0, "default"); r.Transform(bt); a = r.ComputeAlignedRange()
            print(root.split('/')[-1], p.GetName(), "local lo", [round(x*1000,2) for x in a.GetMin()], "hi", [round(x*1000,2) for x in a.GetMax()],
                  "rest", p.GetAttribute("physxCollision:restOffset").Get(), "contact", p.GetAttribute("physxCollision:contactOffset").Get())
