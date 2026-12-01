import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); c = UsdGeom.XformCache()
p = st.GetPrimAtPath("/World/asset_0006/authored/base_link/visual_001/machine_platen_rear_guide_mesh_geometry_001")
P = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get()); W = (np.c_[P, np.ones(len(P))] @ np.array(c.GetLocalToWorldTransform(p)))[:, :3]
d = np.array([0.9131, -0.4078]); n = np.array([0.4078, 0.9131])
u = W[:, :2] @ d; v = W[:, :2] @ n
for a, b, z in sorted(zip(u.round(4), v.round(4), W[:, 2].round(4))): print(a, b, z)
