"""set_depen.py <in.usda> <out.usda> <m/s>: cap physxRigidBody:maxDepenetrationVelocity on every rigid body."""
import sys

from pxr import Sdf, Usd, UsdPhysics

s = Usd.Stage.Open(sys.argv[1])
n = 0
for p in s.Traverse():
    if p.HasAPI(UsdPhysics.RigidBodyAPI):
        p.AddAppliedSchema("PhysxRigidBodyAPI")
        p.CreateAttribute("physxRigidBody:maxDepenetrationVelocity", Sdf.ValueTypeNames.Float).Set(float(sys.argv[3]))
        n += 1
s.GetRootLayer().Export(sys.argv[2])
print("set", n)
