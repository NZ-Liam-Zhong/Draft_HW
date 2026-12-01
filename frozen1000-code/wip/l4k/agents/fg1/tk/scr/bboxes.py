import sys
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ['default','render','proxy'])
for root in sys.argv[2:]:
    for p in st.GetPrimAtPath(root).GetChildren():
        r = cache.ComputeWorldBound(p).ComputeAlignedRange()
        if r.IsEmpty(): continue
        lo, hi = r.GetMin(), r.GetMax()
        print(f"{str(p.GetPath()):45s} x {lo[0]:.3f}..{hi[0]:.3f} y {lo[1]:.3f}..{hi[1]:.3f} z {lo[2]:.3f}..{hi[2]:.3f}")
