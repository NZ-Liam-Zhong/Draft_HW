# fixer1an: 019ff5d7 label bond geometry: bonded vertex local positions (housing frame), free vertices, centroid bounds
import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1])
a = st.GetPrimAtPath("/root/Deformables/adhesive_label_bonded_housing_attachment")
idx = np.array(a.GetAttribute("omniphysics:vtxIndicesSrc0").Get()); L = np.array(a.GetAttribute("omniphysics:localPositionsSrc1").Get(), float)
print("attachment attrs", [x.GetName() for x in a.GetAttributes()])
print("bonded", len(idx), "local bbox mm", np.round(L.min(0)*1000, 2), np.round(L.max(0)*1000, 2), "centroid mm", np.round(L.mean(0)*1000, 2))
lab = st.GetPrimAtPath("/root/Deformables/adhesive_label"); n = len(lab.GetAttribute("points").Get())
free = sorted(set(range(n)) - set(idx.tolist())); print("free vertices", free)
H = UsdGeom.Xformable(st.GetPrimAtPath("/root/Robots/Device/housing")).ComputeLocalToWorldTransform(0)
B = UsdGeom.Xformable(st.GetPrimAtPath("/root/Robots/Device/button")).ComputeLocalToWorldTransform(0)
Hm = np.array([[H[i][j] for j in range(4)] for i in range(4)]).T; Bm = np.array([[B[i][j] for j in range(4)] for i in range(4)]).T
bo = (np.linalg.inv(Hm) @ Bm[:, 3])[:3]; print("button origin in housing frame mm", np.round(bo*1000, 2))
ref = bo / 2  # mean of the two link origins
# free end pressed flat at the bonded z, continuing the label rows: best case = free verts at the far end, flat
Ml = UsdGeom.Xformable(lab).ComputeLocalToWorldTransform(0); Mlm = np.array([[Ml[i][j] for j in range(4)] for i in range(4)]).T
P = np.array(lab.GetAttribute("points").Get(), float); W = (Mlm[:3, :3] @ P.T).T + Mlm[:3, 3]; Lc = (np.linalg.inv(Hm) @ np.c_[W, np.ones(n)].T).T[:, :3]
c_now = Lc.mean(0); print("label centroid now (housing mm)", np.round(c_now*1000, 2), "dist to housing origin", round(1000*np.linalg.norm(c_now), 2), "to link-mean", round(1000*np.linalg.norm(c_now-ref), 2))
F = Lc.copy(); F[free, 2] = L[:, 2].mean()  # free end pressed flat at the bonded height
print("pressed-flat centroid", np.round(F.mean(0)*1000, 2), "dist to link-mean", round(1000*np.linalg.norm(F.mean(0)-ref), 2))
