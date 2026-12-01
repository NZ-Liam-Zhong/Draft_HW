"""hullpose.py STAGED GOAL : per part at the goal pose: collision-hull min distance from inner -y wall (s_hull_min), max s,
min height above floor, origin s/t, and offset of the origin from the hull's u-extent centre (bin body frame planes)."""
import sys, json, numpy as np
from pathlib import Path
from pxr import Usd, UsdGeom, UsdPhysics
from scipy.spatial.transform import Rotation as Rot
S = Path(sys.argv[1]); G = json.load(open(sys.argv[2]))["poses"]
t = json.loads((S / "task_definition.json").read_text()); B = {k: v["body_paths"][0] for k, v in t["native_object_bindings"].items() if v and v.get("body_paths")}
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache(); O = np.array([0.0119, -0.175, 0.517])
u = np.array([0.0086, 0.9902, 0.1392]); u /= np.linalg.norm(u); w = np.array([0.001, -0.1392, 0.9902]); w /= np.linalg.norm(w)
for nm in sorted(G):
    if nm not in B: continue
    p = st.GetPrimAtPath(B[nm]); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p))); V = []
    for q in Usd.PrimRange(p):
        if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI) and UsdPhysics.CollisionAPI(q).GetCollisionEnabledAttr().Get() is not False:
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); V.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3])
    V = np.vstack(V); g = G[nm]; R = Rot.from_quat(g[3:7]).as_matrix(); Wp = V @ R.T + np.array(g[:3]) - O; org = np.array(g[:3]) - O
    s = Wp @ u + 0.0502; tt = Wp @ w + 0.0333; so = org @ u + 0.0502
    print(nm, "s_hull %.4f..%.4f" % (s.min(), s.max()), "floor_min %.4f" % tt.min(), "origin s %.4f t %.4f y %.4f" % (so, org @ w + 0.0333, org[1]), "origin-hullmin %.4f" % (so - s.min()))
