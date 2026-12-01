"""ray_prof.py USDA BODY axis(x|y) fixed_value lo hi n : vertical ray hits (world z) of the body's collision and visual
meshes along a line. (fixer2)"""
import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); c = UsdGeom.XformCache(); bl = st.GetPrimAtPath(sys.argv[2])
ax, fv, lo, hi, n = sys.argv[3], float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6]), int(sys.argv[7])
sets = {"col": [], "vis": []}
for p in Usd.PrimRange(bl):
    if not p.IsA(UsdGeom.Mesh): continue
    m = UsdGeom.Mesh(p); P = np.array(m.GetPointsAttr().Get()); W = (np.c_[P, np.ones(len(P))] @ np.array(c.GetLocalToWorldTransform(p)))[:, :3]
    cnt = np.array(m.GetFaceVertexCountsAttr().Get()); idx = np.array(m.GetFaceVertexIndicesAttr().Get()); tris = []; k = 0
    for cc in cnt:
        for j in range(1, cc - 1): tris.append([idx[k], idx[k + j], idx[k + j + 1]])
        k += cc
    sets["col" if p.HasAPI(UsdPhysics.CollisionAPI) else "vis"].append(W[np.array(tris)])
    print(p.GetPath(), "approx", p.GetAttribute("physics:approximation").Get() if p.HasAPI(UsdPhysics.CollisionAPI) else "-")
def hits(T, xy):
    a = T[:, 0, :2]; u = T[:, 1, :2] - a; w = T[:, 2, :2] - a; d = np.asarray(xy) - a
    det = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]; ok = np.abs(det) > 1e-15
    s = np.divide(d[:, 0] * w[:, 1] - d[:, 1] * w[:, 0], det, out=np.zeros(len(det)), where=ok)
    r = np.divide(u[:, 0] * d[:, 1] - u[:, 1] * d[:, 0], det, out=np.zeros(len(det)), where=ok)
    ok &= (s >= 0) & (r >= 0) & (s + r <= 1)
    z = T[:, 0, 2] + s * (T[:, 1, 2] - T[:, 0, 2]) + r * (T[:, 2, 2] - T[:, 0, 2])
    return sorted(set(np.round(z[ok], 4)))
for k in sets:
    if not sets[k]: continue
    T = np.vstack(sets[k]); print("==", k, len(T), "tris")
    for v in np.linspace(lo, hi, n):
        xy = (fv, v) if ax == "x" else (v, fv)
        print("  %s=%.4f" % ("y" if ax == "x" else "x", v), hits(T, xy))
