import sys, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
# binframe.py SCENE BIN_ASSET OTHER x0 x1 : bin pose; bin floor z under (x0..x1, y ~0); OTHER's collision points in bin frame, y-profile (z range per 4 mm)
st = Usd.Stage.Open(sys.argv[1]); xc = UsdGeom.XformCache()
def pts(a, frameM):
    p = st.GetPrimAtPath(f"/World/{a}/authored/base_link"); V = []
    for q in Usd.PrimRange(p):
        if not q.IsA(UsdGeom.Mesh) or not q.HasAPI(UsdPhysics.CollisionAPI): continue
        P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); V.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ np.linalg.inv(frameM)))[:, :3])
    return np.vstack(V)
Mb = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(f"/World/{sys.argv[2]}/authored/base_link")))
R = Mb[:3, :3]; print("bin origin world", Mb[3, :3].round(4), "scale", np.linalg.norm(R, axis=1).round(4)); Rn = R / np.linalg.norm(R, axis=1, keepdims=True)
print("bin body x,y,z in world:", Rn[0].round(4), Rn[1].round(4), Rn[2].round(4))
x0, x1 = float(sys.argv[4]), float(sys.argv[5])
B = pts(sys.argv[2], Mb); s = B[(B[:, 0] > x0 + 0.01) & (B[:, 0] < x1 - 0.01) & (abs(B[:, 1]) < 0.03)]
print("bin pts under compartment centre: z values", np.unique(s[:, 2].round(4))[:12])
O = pts(sys.argv[3], Mb); s = O[(O[:, 0] > x0) & (O[:, 0] < x1)]
print(sys.argv[3], "pts in x-range", len(s))
for y in np.arange(-0.056, 0.056, 0.004):
    q = s[(s[:, 1] >= y) & (s[:, 1] < y + 0.004)]
    if len(q): print("  y %.3f z %.4f..%.4f n %d" % (y, q[:, 2].min(), q[:, 2].max(), len(q)))
