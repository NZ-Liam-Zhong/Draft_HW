# nudge.py SCENE_USDA PRIM dx dy dz NOTE : add a world translation to a body root's translate op in the root layer (fixer2c)
import sys
from pxr import Usd, UsdGeom, Gf
st = Usd.Stage.Open(sys.argv[1]); p = st.GetPrimAtPath(sys.argv[2]); x = UsdGeom.Xformable(p)
ops = x.GetOrderedXformOps(); t = [o for o in ops if o.GetOpType() == UsdGeom.XformOp.TypeTranslate]
assert t and ops[0].GetOpType() == UsdGeom.XformOp.TypeTranslate, [o.GetOpName() for o in ops]
par = UsdGeom.XformCache().GetParentToWorldTransform(p) if False else UsdGeom.Xformable(p.GetParent()).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
dl = par.GetInverse().TransformDir(Gf.Vec3d(*map(float, sys.argv[3:6])))
if x.GetResetXformStack(): dl = Gf.Vec3d(*map(float, sys.argv[3:6]))
v = t[0].Get(); t[0].Set(type(v)(*(Gf.Vec3d(v) + dl)))
p.SetCustomDataByKey("fixer2c:start_nudge", f"{sys.argv[3:6]} m world: {sys.argv[6]}")
st.GetRootLayer().Save(); print("moved", v, "->", t[0].Get())
