"""slice_local.py USDA BODY axis(x|y) value z : body-LOCAL cross-section: for collision hulls and visual mesh, the
intervals along the other horizontal axis occupied at (axis=value, z), by sampling a fine line. (fixer2)"""
import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
from scipy.spatial import ConvexHull, Delaunay
st = Usd.Stage.Open(sys.argv[1]); c = UsdGeom.XformCache(); bl = st.GetPrimAtPath(sys.argv[2])
ax, val = sys.argv[3], float(sys.argv[4]); zs = [float(z) for z in sys.argv[5].split(",")]
M = np.array(c.GetLocalToWorldTransform(bl)); Minv = np.linalg.inv(M)
cols, vis = [], []
for p in Usd.PrimRange(bl):
    if not p.IsA(UsdGeom.Mesh): continue
    P = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); L = (np.c_[P, np.ones(len(P))] @ (np.array(c.GetLocalToWorldTransform(p)) @ Minv))[:, :3]
    if p.HasAPI(UsdPhysics.CollisionAPI):
        try: cols.append(Delaunay(L))
        except Exception: pass
    else:
        vis.append(L)
V = np.vstack(vis) if vis else None
for z in zs:
    s = np.arange(-0.07, 0.0701, 0.001)
    pts = np.array([[val, t, z] if ax == "x" else [t, val, z] for t in s])
    inside = np.zeros(len(s), bool)
    for d in cols: inside |= d.find_simplex(pts) >= 0
    line = "".join("#" if b else "." for b in inside)
    vline = ""
    if V is not None:
        sel = V[(np.abs(V[:, 2] - z) < 0.002) & (np.abs(V[:, 0 if ax == "x" else 1] - val) < 0.002)]
        occ = set(np.round(sel[:, 1 if ax == "x" else 0], 3))
        vline = "".join("v" if round(t, 3) in occ else " " for t in s)
    print("z=%+.3f col %s" % (z, line)); print("        vis %s" % vline)
print("axis along line:", "y" if ax == "x" else "x", "from -0.070 to 0.070 step 1 mm")
