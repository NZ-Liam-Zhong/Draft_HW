"""flat.py SCENE BODY x y z : print xyzw quat laying BODY flat (minimal rotation body z -> world z) and the flat footprint corners"""
import sys
from pxr import Usd,UsdGeom,Gf
st=Usd.Stage.Open(sys.argv[1]); M=UsdGeom.XformCache().GetLocalToWorldTransform(st.GetPrimAtPath(sys.argv[2]))
R=M.ExtractRotation(); z=R.TransformDir(Gf.Vec3d(0,0,1)); r=Gf.Rotation(z,Gf.Vec3d(0,0,1)); Rn=R*r
q=Rn.GetQuat(); print("q", *[round(v,6) for v in list(q.GetImaginary())+[q.GetReal()]])
for a in (Gf.Vec3d(1,0,0),Gf.Vec3d(0,1,0),Gf.Vec3d(0,0,1)): print("axis",[round(v,3) for v in Rn.TransformDir(a)])
