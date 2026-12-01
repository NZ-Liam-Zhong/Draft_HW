"""setposes.py SCENE PROBE.json NOTE BODY... : set each BODY's world pose to PROBE['final'][BODY] (physx pos + xyzw quat) by
replacing its xformOpOrder with one xformOp:transform:fixer2dSeat (old op values left, unused). fixer2d"""
import sys, json
from pxr import Usd, UsdGeom, Gf
st = Usd.Stage.Open(sys.argv[1]); fin = json.load(open(sys.argv[2]))["final"]; note = sys.argv[3]
for b in sys.argv[4:]:
    p = st.GetPrimAtPath(b); v = fin[b]
    W = Gf.Matrix4d(); W.SetTransform(Gf.Rotation(Gf.Quatd(v[6], v[3], v[4], v[5])), Gf.Vec3d(*v[:3]))
    par = UsdGeom.Xformable(p.GetParent()).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
    x = UsdGeom.Xformable(p); assert not x.GetResetXformStack()
    old = x.ComputeLocalToWorldTransform(Usd.TimeCode.Default()).ExtractTranslation()
    op = x.GetOrderedXformOps(); names = [o.GetOpName() for o in op]
    t = p.GetAttribute("xformOp:transform:fixer2dSeat")
    t = UsdGeom.XformOp(t) if t else x.AddTransformOp(UsdGeom.XformOp.PrecisionDouble, "fixer2dSeat")
    t.Set(W * par.GetInverse()); x.SetXformOpOrder([t])
    p.SetCustomDataByKey("fixer2d:start_pose", f"{note} (previous xformOpOrder {names})")
    print(b, "moved", [round(a - c, 4) for a, c in zip(v[:3], old)])
st.GetRootLayer().Save()
