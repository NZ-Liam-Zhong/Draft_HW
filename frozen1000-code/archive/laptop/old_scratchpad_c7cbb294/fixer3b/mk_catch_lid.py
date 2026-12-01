s=open("catch_test.py").read()
a0=s.index("lo, hi = np.array(cb.GetMin())"); a1=s.index("physx, sim = ")
new='''lo, hi = np.array(cb.GetMin()), np.array(cb.GetMax())
# f3b variant: the push acts VERTICALLY at the lid's free edge (farthest from the hinge axis), with the true lever
hj = next(p for p in stage.Traverse() if p.IsA(UsdPhysics.RevoluteJoint) and str(p.GetPath()).startswith(a.cover.rsplit("/",1)[0]))
J = UsdPhysics.RevoluteJoint(hj); b0 = J.GetBody0Rel().GetTargets()[0]
X0 = UsdGeom.Xformable(stage.GetPrimAtPath(b0)).ComputeLocalToWorldTransform(0)
hp = np.array(X0.Transform(J.GetLocalPos0Attr().Get())); ax = J.GetAxisAttr().Get()
ai = "XYZ".index(ax); axw = np.array(X0.TransformDir(tuple(1.0 if i == ai else 0.0 for i in range(3)))); axw /= np.linalg.norm(axw)
corners = [np.array([x, y, hi[2]]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1])]
def perp(c):
    v = c - hp; v = v - axw * v.dot(axw); v[2] = 0; return float(np.linalg.norm(v))
edge = max(corners, key=perp); lever = perp(edge)
top = edge - (edge - hp) * 0.02
out_dir = np.array([0.0, 0.0, 1.0])
F = 2.0 * cap / lever
print("F3B hinge", np.round(hp,3), ax, "edge", np.round(edge,3), "lever", round(lever,3), "F", round(F,2), flush=True)
'''
s=s[:a0]+new+s[a1:]
s=s.replace("from pxr import Usd, UsdGeom, UsdUtils","from pxr import Usd, UsdGeom, UsdUtils, UsdPhysics")
open("f3b/catch_lid.py","w").write(s)
