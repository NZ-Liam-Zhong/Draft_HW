"""setpose.py SCENE BODY x y z qx qy qz qw NOTE : set body's local xformOp:transform so its world pose = given (physx xyzw quat). fixer2d"""
import sys
from pxr import Usd, UsdGeom, Gf
st = Usd.Stage.Open(sys.argv[1]); p = st.GetPrimAtPath(sys.argv[2]); v = list(map(float, sys.argv[3:10]))
W = Gf.Matrix4d(); W.SetTransform(Gf.Rotation(Gf.Quatd(v[6], v[3], v[4], v[5])), Gf.Vec3d(*v[:3]))
par = UsdGeom.Xformable(p.GetParent()).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
x = UsdGeom.Xformable(p); ops = x.GetOrderedXformOps()
assert len(ops) == 1 and ops[0].GetOpType() == UsdGeom.XformOp.TypeTransform, [o.GetOpName() for o in ops]
old = ops[0].Get(); ops[0].Set(W * par.GetInverse())
p.SetCustomDataByKey("fixer2d:start_pose", sys.argv[10])
st.GetRootLayer().Save(); print("old", old.ExtractTranslation(), "new", ops[0].Get().ExtractTranslation())
