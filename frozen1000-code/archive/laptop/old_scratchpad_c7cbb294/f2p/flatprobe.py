"""flatprobe.py STAGED GOAL OUT PART LIFT [DS] : fixer2p probe: PART turned flat (thin axis -> world z) about its hull centroid, lifted LIFT m and shifted DS m along the row (bin +y)."""
import sys, json, numpy as np
from pathlib import Path
from pxr import Usd, UsdGeom, UsdPhysics
from scipy.spatial.transform import Rotation as Rot
S = Path(sys.argv[1]); G = json.load(open(sys.argv[2])); nm = sys.argv[4]; lift = float(sys.argv[5]); ds = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
B = {k: v["body_paths"][0] for k, v in t["native_object_bindings"].items() if v and v.get("body_paths")}
la = [c for c in tr["success"]["checks"] if c["measure"] == "upright" and c["pred_args"][0] == nm][0]["args"]["local_axis"]
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache(); p = st.GetPrimAtPath(B[nm]); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p))); V = []
for q in Usd.PrimRange(p):
    if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI) and UsdPhysics.CollisionAPI(q).GetCollisionEnabledAttr().Get() is not False:
        P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); V.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3])
V = np.vstack(V); g = G["poses"][nm]; R = Rot.from_quat(g[3:7]); x = np.array(g[:3]); c = x + R.apply(V.mean(0))
l = R.apply(np.array(la) / np.linalg.norm(la)); Ralign, _ = Rot.align_vectors([[0, 0, 1]], [l]); R2 = Ralign * R
u = np.array([0.0086, 0.9902, 0.1392]); u /= np.linalg.norm(u)
x2 = c + np.array([0, 0, lift]) + ds * u - R2.apply(V.mean(0))
G["poses"][nm] = [round(float(z), 6) for z in x2] + [round(float(z), 6) for z in R2.as_quat()]
G["_note"] = G.get("_note", "") + f" | fixer2p NEGATIVE PROBE: {nm} flat (thin axis vertical), lifted {lift} m, shifted {ds} m along the row"
json.dump(G, open(sys.argv[3], "w"), indent=1)
