import sys
from pxr import Usd,UsdGeom,UsdPhysics
st=Usd.Stage.Open(sys.argv[1]); x,y=float(sys.argv[2]),float(sys.argv[3])
bc=UsdGeom.BBoxCache(Usd.TimeCode.Default(),['default','render'])
for p in st.Traverse():
    if not p.IsA(UsdGeom.Gprim): continue
    b=bc.ComputeWorldBound(p).ComputeAlignedRange()
    lo,hi=b.GetMin(),b.GetMax()
    if lo[0]<=x<=hi[0] and lo[1]<=y<=hi[1] and 0.55<hi[2]<0.85:
        print(p.GetPath(), p.GetTypeName(), 'z',round(lo[2],4),round(hi[2],4),'x',round(lo[0],3),round(hi[0],3),'y',round(lo[1],3),round(hi[1],3), p.HasAPI(UsdPhysics.CollisionAPI))
