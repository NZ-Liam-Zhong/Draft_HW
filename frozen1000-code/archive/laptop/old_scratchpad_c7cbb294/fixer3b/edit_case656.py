# fixer3b 2026-11-13, 019ff656 part 2: the precision driver (collider 178 x 18 x 20 mm) must fit the closed tool case.
# Source clip t=55-60 s: the driver is stowed in the case's tray and the lid closed -> geometry bug, fix the case interior.
import sys, shutil
from pxr import Usd, UsdGeom, UsdPhysics, Gf
p = sys.argv[1]; shutil.copy(p, sys.argv[2])  # backup
st = Usd.Stage.Open(p); DZ, DY = 0.006, 0.003
def op(prim, kind):
    for o in UsdGeom.Xformable(prim).GetOrderedXformOps():
        if o.GetOpName() == "xformOp:" + kind: return o
def setv(prim, kind, f):
    o = op(prim, kind); v = list(o.Get()); f(v); o.Set(type(o.Get())(*v))
tray = st.GetPrimAtPath("/ToolCase/tray"); lid = st.GetPrimAtPath("/ToolCase/lid")
# deeper, longer tray (walls 6 mm taller, 3 mm longer each end)
setv(tray.GetChild("floor"), "scale", lambda v: v.__setitem__(1, v[1] + DY))
for n in ("xwallm1", "xwall1"):
    c = tray.GetChild(n); setv(c, "scale", lambda v: (v.__setitem__(1, v[1] + DY), v.__setitem__(2, v[2] + DZ / 2)))
    setv(c, "translate", lambda v: v.__setitem__(2, v[2] + DZ / 2))
for n, s in (("ywallm1", -1), ("ywall1", 1)):
    c = tray.GetChild(n); setv(c, "scale", lambda v: v.__setitem__(2, v[2] + DZ / 2))
    setv(c, "translate", lambda v: (v.__setitem__(1, v[1] + s * DY), v.__setitem__(2, v[2] + DZ / 2)))
# driver bay: the outer +x slot rail and its bit column go (26 mm clear between rail 5 and the wall)
removed = []
for c in list(tray.GetChildren()):
    t = op(c, "translate")
    if c.GetName() == "slotrail6" or (c.GetName().startswith("bit_") and t and abs(t.Get()[0] - 0.04) < 1e-6):
        removed.append(c.GetName()); st.RemovePrim(c.GetPath())
for n in ("claspm0_062", "clasp0_062"):
    setv(tray.GetChild(n), "translate", lambda v: v.__setitem__(2, v[2] + DZ))
# lid raised with the walls, lengthened; its top panel becomes a collider (it is the solid lid the driver sits under)
for c in lid.GetChildren():
    setv(c, "translate", lambda v: v.__setitem__(2, v[2] + DZ))
setv(lid.GetChild("transparent_top"), "scale", lambda v: v.__setitem__(1, v[1] + DY))
UsdPhysics.CollisionAPI.Apply(lid.GetChild("transparent_top"))
for n in ("xrimm1", "xrim1"):
    setv(lid.GetChild(n), "scale", lambda v: v.__setitem__(1, v[1] + DY))
for n, s in (("yrimm1", -1), ("yrim1", 1)):
    setv(lid.GetChild(n), "translate", lambda v: v.__setitem__(1, v[1] + s * DY))
j = UsdPhysics.RevoluteJoint(st.GetPrimAtPath("/ToolCase/Joints/lid_hinge"))
for a in (j.GetLocalPos0Attr(), j.GetLocalPos1Attr()):
    v = a.Get(); a.Set(Gf.Vec3f(v[0], v[1], v[2] + DZ))
st.GetRootLayer().Save(); print("removed", removed)
