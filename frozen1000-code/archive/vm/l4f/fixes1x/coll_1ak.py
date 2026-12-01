# fixer1ak: list a rigid body's collider prims with approximation, offsets and world bbox min z
import sys
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); name = sys.argv[2]
bc = UsdGeom.BBoxCache(0, ["default", "proxy", "render", "guide"])
for p in st.Traverse():
    if name not in str(p.GetPath()): continue
    if p.HasAPI(UsdPhysics.CollisionAPI) or p.HasAPI(UsdPhysics.RigidBodyAPI) or p.HasAPI(UsdPhysics.MassAPI):
        a = {x.GetName(): x.Get() for x in p.GetAttributes() if any(k in x.GetName() for k in ("approximation", "contactOffset", "restOffset", "mass", "collisionEnabled", "torsional"))}
        bb = bc.ComputeWorldBound(p).ComputeAlignedRange()
        print(p.GetPath(), p.GetTypeName(), "zmin %.5f zmax %.5f" % (bb.GetMin()[2], bb.GetMax()[2]), a)
