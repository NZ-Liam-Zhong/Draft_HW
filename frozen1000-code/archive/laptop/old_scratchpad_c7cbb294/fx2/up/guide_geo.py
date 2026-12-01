import sys, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); c = UsdGeom.XformCache()
def W(path):
    p = st.GetPrimAtPath(path); P = np.array(UsdGeom.Mesh(p).GetPointsAttr().Get())
    return (np.c_[P, np.ones(len(P))] @ np.array(c.GetLocalToWorldTransform(p)))[:, :3]
base = "/World/asset_0006/authored/base_link/"
G = W(base + "visual_001/machine_platen_rear_guide_mesh_geometry_001"); Bd = W(base + "visual_000/machine_platen_bed_mesh_geometry_001")
xy = G[:, :2] - G[:, :2].mean(0); U, S, Vt = np.linalg.svd(xy, full_matrices=False); d = Vt[0]; d = d if d[0] > 0 else -d
n = np.array([-d[1], d[0]]);  # left normal
print("guide dir", d.round(4), "yaw deg %.2f" % np.degrees(np.arctan2(d[1], d[0])))
for nm, P in (("guide", G), ("bed", Bd)):
    u = P[:, :2] @ d; v = P[:, :2] @ n
    print(nm, "along [%.4f,%.4f] across [%.4f,%.4f] z [%.4f,%.4f]" % (u.min(), u.max(), v.min(), v.max(), P[:, 2].min(), P[:, 2].max()))
print("normal n (toward +across)", n.round(4))
