import sys
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); bc = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render", "proxy", "guide"])
for p in sys.argv[2:]:
    r = bc.ComputeWorldBound(st.GetPrimAtPath(p)).ComputeAlignedRange(); print(p, [round(x, 4) for x in r.GetMin()], [round(x, 4) for x in r.GetMax()])
