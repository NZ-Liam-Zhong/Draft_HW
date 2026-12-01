import sys
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1])
bc = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render", "proxy", "guide"])
import os
x, y = float(os.environ.get("BX", 0.44)), float(os.environ.get("BY", -0.12))
for pr in st.Traverse():
    if not pr.HasAPI(UsdPhysics.CollisionAPI):
        continue
    r = bc.ComputeWorldBound(pr).ComputeAlignedRange()
    lo, hi = r.GetMin(), r.GetMax()
    if lo[0] - 0.05 <= x <= hi[0] + 0.05 and lo[1] - 0.05 <= y <= hi[1] + 0.05 and hi[2] > 0.76 and lo[2] < 1.2:
        print(pr.GetPath(), [round(v, 3) for v in lo], [round(v, 3) for v in hi])
