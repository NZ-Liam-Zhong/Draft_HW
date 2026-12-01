import sys
from pxr import Usd,UsdGeom,Gf
st=Usd.Stage.Open(sys.argv[1]); c=UsdGeom.XformCache(); bb=UsdGeom.BBoxCache(Usd.TimeCode.Default(),["default"])
for a in sys.argv[2:]:
    p=st.GetPrimAtPath(a); m=c.GetLocalToWorldTransform(p); q=m.ExtractRotationQuat()
    lr=bb.ComputeUntransformedBound(p).ComputeAlignedRange()
    print(a,"q xyzw",[round(v,4) for v in list(q.GetImaginary())+[q.GetReal()]],"local",[round(v,4) for v in lr.GetMin()],[round(v,4) for v in lr.GetMax()],"zaxis",[round(m[2][j],3) for j in range(3)],"xaxis",[round(m[0][j],3) for j in range(3)])
