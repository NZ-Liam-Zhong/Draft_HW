# V1: set coil collider radius back to wire radius (keep coil stiffness/mass/transZ). V2: on shipped, set envelope radii from graft (keep straight-wire stiffness/mass).
import sys
from pxr import Usd
tgt, mode, graft = sys.argv[1], sys.argv[2], sys.argv[3]
s=Usd.Stage.Open(tgt); g=Usd.Stage.Open(graft); n=0
for i in range(24):
    p=f'/root/Rods/spring_cord/seg_{i:03d}/collider'
    a=s.GetPrimAtPath(p).GetAttribute('radius')
    v = 0.0008 if mode=='V1' else g.GetPrimAtPath(p).GetAttribute('radius').Get()
    if abs(a.Get()-v)>1e-9: a.Set(v); n+=1
s.GetRootLayer().Save(); print(mode,'radii changed',n)
