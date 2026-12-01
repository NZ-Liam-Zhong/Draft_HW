"""disc_view.py SCENE : silhouette height/width and lower sag/half-width of one asset_0009 pile disc vs view angle gamma
(angle between view direction and the disc plane), orthographic. For matching the source frame t=118 s."""
import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); xc = UsdGeom.XformCache()
q = st.GetPrimAtPath("/World/asset_0009/authored/base_link/collision_0"); me = UsdGeom.Mesh(q)
P = np.array(me.GetPointsAttr().Get(), float); W = (np.c_[P, np.ones(len(P))] @ np.array(xc.GetLocalToWorldTransform(q)))[:, :3]
V = W[:144]; c = V.mean(0); X = V - c; ev, E = np.linalg.eigh(X.T @ X); n = E[:, 0]
e1 = np.cross(n, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)   # e1 in-plane horizontal, e2 in-plane 'up'
print("thick", np.ptp(X @ n).round(4), "diam", np.ptp(X @ e1).round(4))
for g in range(0, 41, 2):
    gr = np.radians(g); d = -np.cos(gr) * e2 + np.sin(gr) * n      # view direction: from above the disc rim, tilted g toward the +n face
    up = np.cross(d, e1); up /= np.linalg.norm(up)
    x = X @ e1; y = X @ up; Wd = np.ptp(x); H = np.ptp(y)
    ext = np.abs(x) > 0.97 * np.abs(x).max(); sag_lo = y[ext].mean() - y.min(); sag_hi = y.max() - y[ext].mean()
    print("gamma %2d  H/W %.3f  lower_sag/a %.3f  upper_sag/a %.3f" % (g, H / Wd, sag_lo / (Wd / 2), sag_hi / (Wd / 2)))
