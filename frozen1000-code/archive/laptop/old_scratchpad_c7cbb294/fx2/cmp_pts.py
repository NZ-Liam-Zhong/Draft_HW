import sys, numpy as np
from pxr import Usd, UsdGeom
def pts(f, path):
    st = Usd.Stage.Open(f); p = st.GetPrimAtPath(path)
    m = [q for q in Usd.PrimRange(p) if q.IsA(UsdGeom.Mesh)][0]
    M = np.array(UsdGeom.XformCache().GetLocalToWorldTransform(m))
    P = np.array(UsdGeom.Mesh(m).GetPointsAttr().Get()); return (np.c_[P, np.ones(len(P))] @ M)[:, :3], m
a, ma = pts(sys.argv[1], sys.argv[3]); b, mb = pts(sys.argv[2], sys.argv[3])
print("n", len(a), len(b), "bbox a", a.min(0).round(3), a.max(0).round(3), "bbox b", b.min(0).round(3), b.max(0).round(3))
if len(a) == len(b):
    d = np.linalg.norm(a - b, axis=1); print("point diff max %.4f mean %.4f" % (d.max(), d.mean()))
for m in (ma, mb):
    print(m.GetPath(), {k: m.GetAttribute(k).Get() for k in [n for n in m.GetPropertyNames() if "physx" in n.lower() and "rest" in n.lower()][:6]})
