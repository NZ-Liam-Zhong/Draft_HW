"""yawprobe.py STAGED GOAL OUT PART DEG : fixer2p probe: rotate PART about world z through its collision-hull centroid by DEG."""
import sys, json, numpy as np
from pathlib import Path
from pxr import Usd, UsdGeom, UsdPhysics
from scipy.spatial.transform import Rotation as Rot
S = Path(sys.argv[1]); G = json.load(open(sys.argv[2])); nm = sys.argv[4]; deg = float(sys.argv[5])
t = json.loads((S / "task_definition.json").read_text()); B = {k: v["body_paths"][0] for k, v in t["native_object_bindings"].items() if v and v.get("body_paths")}
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache(); p = st.GetPrimAtPath(B[nm]); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p))); V = []
for q in Usd.PrimRange(p):
    if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI) and UsdPhysics.CollisionAPI(q).GetCollisionEnabledAttr().Get() is not False:
        P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); V.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3])
V = np.vstack(V); g = G["poses"][nm]; R = Rot.from_quat(g[3:7]); x = np.array(g[:3]); c = x + R.apply(V.mean(0))
Rz = Rot.from_euler("z", deg, degrees=True); x2 = c + Rz.apply(x - c); q2 = (Rz * R).as_quat()
G["poses"][nm] = [round(float(z), 6) for z in x2] + [round(float(z), 6) for z in q2]
G["_note"] = G.get("_note", "") + f" | fixer2p NEGATIVE PROBE: {nm} yawed {deg} deg about world z (hull centroid)"
json.dump(G, open(sys.argv[3], "w"), indent=1)
