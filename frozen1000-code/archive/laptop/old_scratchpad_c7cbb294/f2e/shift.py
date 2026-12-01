"""shift.py SCENE NOTE BODY=dx,dy,dz ... : translate each body in world by (dx,dy,dz) m, keeping its rotation/scale (fixer2e)"""
import sys
from pxr import Usd, UsdGeom, Gf
st = Usd.Stage.Open(sys.argv[1]); note = sys.argv[2]
for arg in sys.argv[3:]:
    b, d = arg.split("="); d = Gf.Vec3d(*map(float, d.split(",")))
    p = st.GetPrimAtPath(b); x = UsdGeom.Xformable(p); ops = x.GetOrderedXformOps()
    par = UsdGeom.Xformable(p.GetParent()).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
    old = x.ComputeLocalToWorldTransform(Usd.TimeCode.Default()).ExtractTranslation()
    if len(ops) == 1 and ops[0].GetOpType() == UsdGeom.XformOp.TypeTransform:
        W = ops[0].Get() * par; T = Gf.Matrix4d(1.0); T.SetTranslateOnly(d); ops[0].Set(W * T * par.GetInverse())
    elif not ops:   # no local ops (identity): add one translate op
        x.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble, "fixer2eSeat").Set(Gf.Vec3d(par.GetInverse().TransformDir(d)))
    else:   # translate op first in the stack: shift it by d expressed in the parent frame
        assert ops[0].GetOpType() == UsdGeom.XformOp.TypeTranslate, [o.GetOpName() for o in ops]
        ops[0].Set(type(ops[0].Get())(ops[0].Get() + Gf.Vec3d(par.GetInverse().TransformDir(d))))
    p.SetCustomDataByKey("fixer2e:reseat", f"world shift {tuple(round(v, 4) for v in d)} m: {note}")
    print(b, "world", [round(v, 4) for v in old], "->", [round(v, 4) for v in x.ComputeLocalToWorldTransform(Usd.TimeCode.Default()).ExtractTranslation()])
st.GetRootLayer().Save()
