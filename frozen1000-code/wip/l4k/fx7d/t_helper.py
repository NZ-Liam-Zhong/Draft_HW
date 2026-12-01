# offline check of volume_bind_pose on a usd-core stage (no Isaac app): export copy of GX011128 e09
import sys; sys.path.insert(0, sys.argv[1])
from pxr import Usd
import level1 as L1
st = Usd.Stage.Open(sys.argv[2])
r = L1.volume_bind_pose(st)
print(r)
r2 = L1.volume_bind_pose(st)
print("second call bound", len(r2["bound"]))
