# fixer1an: in-tray stock (devices, sleeves, cords) bboxes and the packing_bag prim pose
import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); bc = UsdGeom.BBoxCache(0, ["default", "proxy", "render", "guide"])
for p in st.Traverse():
    s = str(p.GetPath()); nm = s.rsplit("/", 1)[-1]
    if s.count("/") != 3: continue
    if not any(nm.startswith(k) for k in ("stock_device_", "stock_bag_", "stock_cord_", "stock_button_", "tray_", "finished_tray")): continue
    r = bc.ComputeWorldBound(p).ComputeAlignedRange(); lo, hi = np.array(r.GetMin()), np.array(r.GetMax())
    if hi[0] > -0.1: continue
    print(nm, np.round(lo, 4), np.round(hi, 4))
b = st.GetPrimAtPath("/root/Deformables/packing_bag"); M = UsdGeom.Xformable(b).ComputeLocalToWorldTransform(0)
print("packing_bag prim M", [[round(M[i][j], 5) for j in range(4)] for i in range(4)])
P = np.array(b.GetAttribute("points").Get(), float); Mm = np.array([[M[i][j] for j in range(4)] for i in range(4)]).T
W = (Mm[:3, :3] @ P.T).T + Mm[:3, 3]; print("bag pts", len(W), np.round(W.min(0), 4), np.round(W.max(0), 4), "z levels", np.unique(np.round(W[:, 2], 4))[:10])
