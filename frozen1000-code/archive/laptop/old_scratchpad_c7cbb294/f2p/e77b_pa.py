"""e77b_pa.py STAGED GOAL... : fixer2p per-part pose analysis of e77b goals: hull centroid (v across, t above floor, s from -y wall),
hull s range, signed bin-frame lean of the thin axis (deg, + = top toward -y), world |thin.z| (lean check), row value (horizontal proj . y)."""
import sys, json, numpy as np
from pathlib import Path
from pxr import Usd, UsdGeom, UsdPhysics
from scipy.spatial.transform import Rotation as Rot
S = Path(sys.argv[1]); t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
B = {k: v["body_paths"][0] for k, v in t["native_object_bindings"].items() if v and v.get("body_paths")}
la = {c["pred_args"][0]: np.array(c["args"]["local_axis"], float) for c in tr["success"]["checks"] if c["measure"] == "upright" and "local_axis" in c["args"]}
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache(); O = np.array([0.0119, -0.175, 0.517])
u = np.array([0.0086, 0.9902, 0.1392]); u /= np.linalg.norm(u); w = np.array([0.001, -0.1392, 0.9902]); w /= np.linalg.norm(w); v = np.cross(u, w)
H = {}
for nm in la:
    p = st.GetPrimAtPath(B[nm]); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p))); V = []
    for q in Usd.PrimRange(p):
        if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI) and UsdPhysics.CollisionAPI(q).GetCollisionEnabledAttr().Get() is not False:
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); V.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3])
    H[nm] = np.vstack(V)
for gp in sys.argv[2:]:
    G = json.load(open(gp))["poses"]; print(gp)
    for nm in sorted(la):
        if nm not in G: continue
        g = G[nm]; R = Rot.from_quat(g[3:7]).as_matrix(); W = H[nm] @ R.T + np.array(g[:3]) - O; c = W.mean(0)
        l = R @ (la[nm] / np.linalg.norm(la[nm])); l = l if l @ u >= 0 else -l
        hp = np.array([l[0], l[1], 0.0]); row = abs(hp[1]) / np.linalg.norm(hp)
        lean_bin = np.degrees(np.arctan2(l @ w, l @ u))   # + : normal tilts up => top toward ... (sign only)
        yaw_bin = np.degrees(np.arctan2(l @ v, l @ u))
        s = W @ u + 0.0502
        print("  %s v %+.4f t %.4f s %.4f s_hull %.4f..%.4f leanbin %+.1f yawbin %+.1f |l.z| %.3f row %.4f" % (nm, c @ v, c @ w + 0.0333, c @ u + 0.0502, s.min(), s.max(), lean_bin, yaw_bin, abs(l[2]), row))
