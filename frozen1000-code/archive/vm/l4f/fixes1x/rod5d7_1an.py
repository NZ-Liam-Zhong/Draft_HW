# fixer1an: rod joint frames and capsule dims for one rod
import sys
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); root = sys.argv[2]
n = 0
for p in st.Traverse():
    s = str(p.GetPath())
    if not s.startswith(root): continue
    if p.IsA(UsdPhysics.Joint):
        j = UsdPhysics.Joint(p)
        if n < 4 or s.endswith(("22", "23", "_0", "close")) or "close" in s:
            print(s, p.GetTypeName(), j.GetBody0Rel().GetTargets(), j.GetBody1Rel().GetTargets(), j.GetLocalPos0Attr().Get(), j.GetLocalPos1Attr().Get(), j.GetLocalRot0Attr().Get(), j.GetLocalRot1Attr().Get(), {a.GetName(): a.Get() for a in p.GetAttributes() if "limit" in a.GetName().lower()})
        n += 1
    elif p.GetTypeName() in ("Capsule", "Cylinder") and ("seg_000" in s or "seg_001/" in s or "seg_023" in s):
        print(s, p.GetTypeName(), {a.GetName(): a.Get() for a in p.GetAttributes() if a.GetName() in ("height", "radius", "axis", "xformOp:translate", "xformOp:orient")})
print("joints", n)
