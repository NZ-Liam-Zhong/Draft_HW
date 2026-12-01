s=open("catch_test.py").read()
a0=s.index("lo, hi = np.array(cb.GetMin())"); a1=s.index("physx, sim = ")
new='''lo, hi = np.array(cb.GetMin()), np.array(cb.GetMax())
# f3b variant 3: the push acts along world z at the midpoint of the lid's FREE edge (the top edge farthest from the
# hinge axis), opening = up, closing = down, magnitude 2 x cap / (hinge-to-edge distance): 2x the catch's torque cap.
hj = next(p for p in stage.Traverse() if p.IsA(UsdPhysics.RevoluteJoint) and str(p.GetPath()).startswith(a.cover.rsplit("/",1)[0]))
J = UsdPhysics.RevoluteJoint(hj); assert str(J.GetBody1Rel().GetTargets()[0]) == a.cover
XL = UsdGeom.Xformable(stage.GetPrimAtPath(a.cover)).ComputeLocalToWorldTransform(0)
ai = "XYZ".index(J.GetAxisAttr().Get())
hw = np.array(XL.Transform(Gf.Vec3d(*J.GetLocalPos1Attr().Get())))
axw = np.array(XL.TransformDir(Gf.Rotation(J.GetLocalRot1Attr().Get()).TransformDir(Gf.Vec3d(*[float(i == ai) for i in range(3)])))); axw /= np.linalg.norm(axw)
wb = bc.ComputeWorldBound(stage.GetPrimAtPath(a.cover)); M = wb.GetMatrix(); r = wb.GetRange()
cs = [np.array(M.Transform(Gf.Vec3d(x, y, z))) for x in (r.GetMin()[0], r.GetMax()[0]) for y in (r.GetMin()[1], r.GetMax()[1]) for z in (r.GetMin()[2], r.GetMax()[2])]
def perp(c):
    v = c - hw; v = v - axw * v.dot(axw); v[2] = 0; return float(np.linalg.norm(v))
zt = max(c[2] for c in cs); topc = sorted([c for c in cs if c[2] > zt - 1e-6], key=perp)[-2:]
top = (topc[0] + topc[1]) / 2; lever = perp(top)
out_dir = np.array([0.0, 0.0, 1.0])
F = 2.0 * cap / lever
print("F3B hinge_w", np.round(hw,3), "axis_w", np.round(axw,3), "edge_w", np.round(top,3), "lever", round(lever,3), "F", round(F,2), flush=True)
'''
s=s[:a0]+new+s[a1:]
s=s.replace("from pxr import Usd, UsdGeom, UsdUtils","from pxr import Usd, UsdGeom, UsdUtils, UsdPhysics, Gf")
open("f3b/catch_lid.py","w").write(s)
