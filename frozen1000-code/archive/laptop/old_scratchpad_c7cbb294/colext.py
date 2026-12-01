import sys, numpy as np
from pxr import Usd,UsdGeom,UsdPhysics
st=Usd.Stage.Open(sys.argv[1]); xc=UsdGeom.XformCache()
for b in sys.argv[2:]:
    bp=st.GetPrimAtPath(b); Bi=xc.GetLocalToWorldTransform(bp).GetInverse(); pts=[]
    for p in Usd.PrimRange(bp):
        if "PhysicsCollisionAPI" in str(p.GetMetadata("apiSchemas")) and p.IsA(UsdGeom.Mesh):
            M=xc.GetLocalToWorldTransform(p)*Bi
            for v in p.GetAttribute("points").Get(): pts.append(list(M.Transform(v)))
    a=np.array(pts); print(b[-26:-19],len(a),"lo",a.min(0).round(4),"hi",a.max(0).round(4))
