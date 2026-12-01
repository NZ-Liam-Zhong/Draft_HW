"""jar_geo.py USDA BODY : collision vs visual geometry of a container in its local frame (fixer2)."""
import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); c = UsdGeom.XformCache()
bl = st.GetPrimAtPath(sys.argv[2]); M = np.array(c.GetLocalToWorldTransform(bl))
print("body world origin", M[3, :3].round(4), "z-axis(world) of body", M[2, :3].round(3))
vis, col = [], []
for p in Usd.PrimRange(bl):
    if not p.IsA(UsdGeom.Mesh): continue
    P = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get())
    L = np.array(c.GetLocalToWorldTransform(p)) @ np.linalg.inv(M)
    lp = (np.c_[P, np.ones(len(P))] @ L)[:, :3]
    (col if p.HasAPI(UsdPhysics.CollisionAPI) else vis).append(lp)
    if p.HasAPI(UsdPhysics.CollisionAPI) and len(col) == 1:
        print("collision prim example", p.GetPath(), p.GetAttribute("physics:approximation").Get())
print("n visual meshes", len(vis), "n collision meshes", len(col))
V = np.vstack(vis); print("visual bbox", V.min(0).round(4), V.max(0).round(4))
C = np.vstack(col); print("collision bbox", C.min(0).round(4), C.max(0).round(4))
# collision hull boxes summary by x/y bins
boxes = np.array([[*h.min(0), *h.max(0)] for h in col])
for zc in np.arange(V.min(0)[2], V.max(0)[2], 0.01):
    sel = boxes[(boxes[:, 2] <= zc) & (boxes[:, 5] >= zc)]
    vs = V[np.abs(V[:, 2] - zc) < 0.004]
    print("z %.3f  col hulls %3d x[%.3f,%.3f] y[%.3f,%.3f] | vis x[%.3f,%.3f] y[%.3f,%.3f]" % (
        zc, len(sel), *((sel[:, 0].min(), sel[:, 3].max(), sel[:, 1].min(), sel[:, 4].max()) if len(sel) else (0, 0, 0, 0)),
        *((vs[:, 0].min(), vs[:, 0].max(), vs[:, 1].min(), vs[:, 1].max()) if len(vs) else (0, 0, 0, 0))))
# occupancy map of collision at mid height (cells covered by any hull bbox) in x
for zc in (-0.02, 0.0, 0.02):
    print("z=%.2f occupancy (x rows -0.06..0.06, y cols -0.06..0.06; # = any hull bbox)" % zc)
    for x in np.arange(-0.06, 0.061, 0.006):
        row = ""
        for y in np.arange(-0.06, 0.061, 0.006):
            row += "#" if np.any((boxes[:, 0] <= x) & (boxes[:, 3] >= x) & (boxes[:, 1] <= y) & (boxes[:, 4] >= y) & (boxes[:, 2] <= zc) & (boxes[:, 5] >= zc)) else "."
        print("  %+.3f %s" % (x, row))
