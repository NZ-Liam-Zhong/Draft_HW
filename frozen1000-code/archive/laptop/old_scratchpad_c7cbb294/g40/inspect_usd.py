import sys
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render])
w = st.GetDefaultPrim() or st.GetPseudoRoot(); print("default", w.GetPath(), "mpu", UsdGeom.GetStageMetersPerUnit(st))
def show(p, depth):
    b = cache.ComputeWorldBound(p).ComputeAlignedRange()
    print("  " * depth, p.GetName(), p.GetTypeName(), None if b.IsEmpty() else [round(x, 2) for x in (b.GetMax() - b.GetMin())])
for p in w.GetChildren():
    show(p, 1)
    if len(sys.argv) > 2:
        for q in p.GetChildren()[:15]: show(q, 2)
