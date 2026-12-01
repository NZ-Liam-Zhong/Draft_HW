"""slice_world.py USDA BODY z1,z2,... : WORLD xy occupancy maps of a body's collision hulls (#) vs its visual surface
(v, within 1.5 mm of the plane) at world heights. Grid 2 mm over the body's world bbox. (fixer2)"""
import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
from scipy.spatial import Delaunay
st = Usd.Stage.Open(sys.argv[1]); c = UsdGeom.XformCache(); bl = st.GetPrimAtPath(sys.argv[2]); zs = [float(z) for z in sys.argv[3].split(",")]
cols, vis = [], []
for p in Usd.PrimRange(bl):
    if not p.IsA(UsdGeom.Mesh): continue
    P = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); W = (np.c_[P, np.ones(len(P))] @ np.array(c.GetLocalToWorldTransform(p)))[:, :3]
    if p.HasAPI(UsdPhysics.CollisionAPI):
        try: cols.append(Delaunay(W))
        except Exception: pass
    else: vis.append(W)
V = np.vstack(vis); lo, hi = V.min(0), V.max(0); print("visual world bbox", lo.round(4), hi.round(4), "hulls", len(cols))
xs = np.arange(lo[0] - 0.004, hi[0] + 0.0041, 0.002); ys = np.arange(lo[1] - 0.004, hi[1] + 0.0041, 0.002)
for z in zs:
    print("world z=%.3f  (rows y high->low, cols x %.3f..%.3f)" % (z, xs[0], xs[-1]))
    vz = V[np.abs(V[:, 2] - z) < 0.0015]
    for y in ys[::-1]:
        pts = np.array([[x, y, z] for x in xs]); ins = np.zeros(len(xs), bool)
        for d in cols: ins |= d.find_simplex(pts) >= 0
        row = ""
        for i, x in enumerate(xs):
            hv = len(vz) and np.any((np.abs(vz[:, 0] - x) < 0.0012) & (np.abs(vz[:, 1] - y) < 0.0012))
            row += "#" if ins[i] else ("v" if hv else ".")
        print("  %.3f %s" % (y, row))
