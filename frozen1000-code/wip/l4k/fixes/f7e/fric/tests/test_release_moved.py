"""f7e: friction_release_moved (mech_runtime): as-built friction bonds are released when the goal moved the contact away."""
import sys
sys.path.insert(0, sys.argv[1])  # dir with mech_runtime.py
import mech_runtime as mr
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics


def build():
    s = Usd.Stage.CreateInMemory()
    UsdGeom.Xform.Define(s, "/root")
    box = UsdGeom.Cube.Define(s, "/root/support"); box.AddTranslateOp().Set(Gf.Vec3d(0, 0, -0.5))
    UsdPhysics.RigidBodyAPI.Apply(box.GetPrim())
    m = UsdGeom.Mesh.Define(s, "/root/pad"); m.AddTranslateOp().Set(Gf.Vec3d(0, 0, 0))
    pts = [Gf.Vec3f(x, y, 0.5) for x in (0, .1) for y in (0, .1)]  # bottom vertices on the box top (z=0.5 local of box? world 0)
    pts = [Gf.Vec3f(p[0], p[1], 0.0) for p in pts]
    m.CreatePointsAttr(pts)
    a = s.DefinePrim("/root/Mechanisms/f/bonds", "OmniPhysicsVtxXformAttachment")
    loc = [Gf.Vec3f(p[0], p[1], 0.5) for p in pts]  # box frame (box at z=-0.5)
    a.CreateAttribute("rss:rowVtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set([0, 1, 2, 3])
    a.CreateAttribute("rss:rowLocalPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set(loc)
    a.CreateAttribute("rss:rowBonded", Sdf.ValueTypeNames.BoolArray).Set([True, True, True, False])
    a.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set([0, 1, 2])
    a.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set(loc[:3])
    a.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool).Set(True)
    d = {"name": "f", "type": "stick", "bodies": ["/root/pad", "/root/support"],
         "params": {"mode": "friction", "attach": "vtx_xform", "attachments": ["/root/Mechanisms/f/bonds"], "pos_tol_m": 0.001}}
    return s, d, m, box


ok = True
s, d, m, box = build()
r = mr.friction_release_moved(s, [d]); a = s.GetPrimAtPath("/root/Mechanisms/f/bonds")
ok &= r == {} and list(a.GetAttribute("omniphysics:vtxIndicesSrc0").Get()) == [0, 1, 2]
print("unmoved:", r, "PASS" if ok else "FAIL")
s, d, m, box = build()
m.GetPrim().GetAttribute("xformOp:translate").Set(Gf.Vec3d(0.2, 0, 0.0005))  # within tol? no: 0.2 m away
r = mr.friction_release_moved(s, [d]); a = s.GetPrimAtPath("/root/Mechanisms/f/bonds")
c = r == {"f": 3} and list(a.GetAttribute("omniphysics:vtxIndicesSrc0").Get()) == [] and not a.GetAttribute("omniphysics:attachmentEnabled").Get() \
    and list(a.GetAttribute("rss:rowBonded").Get()) == [False] * 4
ok &= c; print("upper moved:", r, "PASS" if c else "FAIL")
s, d, m, box = build()
m.GetPrim().GetAttribute("xformOp:translate").Set(Gf.Vec3d(0, 0, 0.0005))  # 0.5 mm: inside tol, kept
r = mr.friction_release_moved(s, [d]); c = r == {}
ok &= c; print("0.5 mm (in tol):", r, "PASS" if c else "FAIL")
s, d, m, box = build()
box.GetPrim().GetAttribute("xformOp:translate").Set(Gf.Vec3d(0, 0.3, -0.5))  # the support moved
r = mr.friction_release_moved(s, [d]); c = r == {"f": 3}
ok &= c; print("support moved:", r, "PASS" if c else "FAIL")
print("ALL PASS" if ok else "SOME FAIL"); sys.exit(0 if ok else 1)
