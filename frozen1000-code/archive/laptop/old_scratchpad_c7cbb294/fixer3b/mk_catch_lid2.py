s=open("catch_test.py").read()
a0=s.index("lo, hi = np.array(cb.GetMin())"); a1=s.index("physx, sim = ")
new='''lo, hi = np.array(cb.GetMin()), np.array(cb.GetMax())
# f3b variant 2: the push acts along world z at the midpoint of the lid's FREE edge (the lid edge opposite its hinge),
# opening = up, closing = down, magnitude 2 x cap / (hinge-to-edge distance): the catch sees 2x its torque cap.
hj = next(p for p in stage.Traverse() if p.IsA(UsdPhysics.RevoluteJoint) and str(p.GetPath()).startswith(a.cover.rsplit("/",1)[0]))
J = UsdPhysics.RevoluteJoint(hj); assert str(J.GetBody1Rel().GetTargets()[0]) == a.cover
XL = UsdGeom.Xformable(stage.GetPrimAtPath(a.cover)).ComputeLocalToWorldTransform(0)
hl = np.array(J.GetLocalPos1Attr().Get(), float)
axl = np.array(Gf.Rotation(J.GetLocalRot1Attr().Get()).TransformDir(Gf.Vec3d("XYZ".index(J.GetAxisAttr().Get()) == 0, "XYZ".index(J.GetAxisAttr().Get()) == 1, "XYZ".index(J.GetAxisAttr().Get()) == 2)))
lb = bc.ComputeUntransformedBound(stage.GetPrimAtPath(a.cover)).GetRange(); llo, lhi = np.array(lb.GetMin()), np.array(lb.GetMax())
c = (llo + lhi) / 2; v = c - hl; v -= axl * v.dot(axl); v[2] = 0; u = v / np.linalg.norm(v)
depth = max(float((corner - hl).dot(u)) for corner in [np.array([x, y, 0.0]) for x in (llo[0], lhi[0]) for y in (llo[1], lhi[1])])
el = hl + u * depth; el[2] = lhi[2]; el = el - axl * (el - c).dot(axl)
top = np.array(XL.Transform(Gf.Vec3d(*el))); hw = np.array(XL.Transform(Gf.Vec3d(*hl)))
lever = depth
out_dir = np.array([0.0, 0.0, 1.0])
F = 2.0 * cap / lever
print("F3B hinge_w", np.round(hw,3), "edge_w", np.round(top,3), "lever", round(lever,3), "F", round(F,2), flush=True)
'''
s=s[:a0]+new+s[a1:]
s=s.replace("from pxr import Usd, UsdGeom, UsdUtils","from pxr import Usd, UsdGeom, UsdUtils, UsdPhysics, Gf")
open("f3b/catch_lid.py","w").write(s)
