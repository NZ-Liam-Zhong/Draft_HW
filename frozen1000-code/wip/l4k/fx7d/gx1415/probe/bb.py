import sys
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); bc = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render", "proxy"])
root = st.GetPrimAtPath("/root/Robots/rear_caster_assembly")
for p in Usd.PrimRange(root):
    if p.HasAPI(UsdPhysics.CollisionAPI):
        r = bc.ComputeWorldBound(p).ComputeAlignedRange()
        print(f"{p.GetPath().pathString.split('/')[-2]:22s} {p.GetName():22s} zmin {r.GetMin()[2]:.4f} x[{r.GetMin()[0]:.3f},{r.GetMax()[0]:.3f}] y[{r.GetMin()[1]:.3f},{r.GetMax()[1]:.3f}]")
