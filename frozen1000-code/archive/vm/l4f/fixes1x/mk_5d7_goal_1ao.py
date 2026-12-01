# fixer1ao 2026-11-14 (from fixer1an mk_5d7_goal_1an.py): assembly centre and seal x are computed, not hard-coded.
# fixer1an 2026-11-14: 019ff5d7 pack input goal. Device flat (label up, housing frame = asset frame), the bonded label moved
# rigidly with it (its bond stays consistent), spring_cord per segment from cordpose_1an.py (threaded, re-posed beside the
# device), packing_bag translated flat onto the tray stock layer, seal closed.
# usage: isaac python mk_5d7_goal_1an.py scene.usda cord.json OUT.json bag_cx bag_cy bag_bottom_z
import sys, json, numpy as np
from pxr import Usd, UsdGeom
from scipy.spatial.transform import Rotation as Rot
st = Usd.Stage.Open(sys.argv[1]); C = json.load(open(sys.argv[2])); OUT = sys.argv[3]
bcx, bcy, bz = map(float, sys.argv[4:7])
def M(path):
    m = UsdGeom.Xformable(st.GetPrimAtPath(path)).ComputeLocalToWorldTransform(0)
    return np.array([[m[i][j] for j in range(4)] for i in range(4)]).T
def pose(T): return [*map(float, T[:3, 3]), *map(float, Rot.from_matrix(T[:3, :3]).as_quat())]
bag = st.GetPrimAtPath("/root/Deformables/packing_bag"); Mb = M("/root/Deformables/packing_bag")
P = np.array(bag.GetAttribute("points").Get(), float); W = (Mb[:3, :3] @ P.T).T + Mb[:3, 3]
lo, hi = W.min(0), W.max(0)
# seal x: mean world x of the packing_bag_seal strip points (bundle), else the old .611
seal_x = 0.611
for p in st.Traverse():
    n = str(p.GetPath())
    if "packing_bag_seal" in n and p.GetTypeName() in ("Mesh", "Points"):
        pts = p.GetAttribute("points").Get()
        if pts:
            Ms = M(n); Q = (Ms[:3, :3] @ np.array(pts, float).T).T + Ms[:3, 3]; seal_x = float(Q[:, 0].mean()); break
if len(sys.argv) > 7: seal_x = float(sys.argv[7])
print("seal_x", round(seal_x, 4), "bag x", round(lo[0], 4), round(hi[0], 4))
ic = np.array([(lo[0] + seal_x) / 2, (lo[1] + hi[1]) / 2])
d = np.array([bcx - ic[0], bcy - ic[1], bz - lo[2]])
Tb = Mb.copy(); Tb[:3, 3] += d
H = M("/root/Robots/Device/housing")
# assembly footprint centre (housing frame), written by cordbeside_1ao.py / asm_1ao.py into the cord json
asm_c = np.array(C.get("asm_centre", [0.0165, -0.0275]))
T = np.eye(4); T[:3, 3] = [bcx - asm_c[0], bcy - asm_c[1], bz + 0.0015 + 0.0067]
g = {"poses": {}, "mechanisms": {"packing_bag_seal": "closed"}}
g["poses"]["packing_bag"] = pose(Tb)
g["poses"]["red_device"] = pose(T)
g["poses"]["adhesive_label"] = pose(T @ np.linalg.inv(H) @ M("/root/Deformables/adhesive_label"))
for i, Ml in enumerate(C["seg_local_M"]):
    g["poses"][f"/root/Rods/spring_cord/seg_{i:03d}"] = pose(T @ np.array(Ml))
g["_fixer1ao"] = {"asm_centre": asm_c.tolist(), "seal_x": seal_x}
g["_fixer1an"] = {"cord_layout": C["params"], "bag_interior_centre": [bcx, bcy], "bag_bottom_z": bz}
json.dump(g, open(OUT, "w"), indent=1); print("bag delta", np.round(d, 4), "device", np.round(T[:3, 3], 4))
