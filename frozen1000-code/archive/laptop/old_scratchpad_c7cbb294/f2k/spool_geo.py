"""spool_geo.py STAGED GOAL.json : PCA axes of spools (body frame), start + goal world directions (fixer2k)"""
import json, sys, math
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
S = Path(sys.argv[1]); G = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {"poses": {}}
t = json.loads((S / "task_definition.json").read_text())
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache()
B = {k: v["body_paths"][0] for k, v in t["native_object_bindings"].items() if v and v.get("body_paths")}
def qmat(q):
    x, y, z, w = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def verts(path):
    p = st.GetPrimAtPath(path); Mw = np.array(xc.GetLocalToWorldTransform(p)); out = []
    for q in Usd.PrimRange(p):
        if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI):
            en = UsdPhysics.CollisionAPI(q).GetCollisionEnabledAttr().Get()
            if en is False: continue
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); out.append((np.c_[P, np.ones(len(P))] @ np.array(xc.GetLocalToWorldTransform(q)))[:, :3])
    W = np.vstack(out); R = Mw[:3, :3] / np.linalg.norm(Mw[:3, :3], axis=1, keepdims=True); T = Mw[3, :3]
    return (W - T) @ np.linalg.inv(R), R
res = {}
for k in sorted(B, key=lambda s: (s.rstrip("0123456789"), int(''.join(c for c in s if c.isdigit()) or 0))):
    if "spool" not in k: continue
    V, R = verts(B[k]); C = V - V.mean(0); ev, E = np.linalg.eigh(np.cov(C.T))
    ext = [float(np.ptp(C @ E[:, i])) for i in range(3)]
    # symmetry axis = the eigen-axis whose eigenvalue differs most from the other two
    gaps = [abs(ev[0]-ev[1])+abs(ev[0]-ev[2]), abs(ev[1]-ev[0])+abs(ev[1]-ev[2]), abs(ev[2]-ev[0])+abs(ev[2]-ev[1])]; i = int(np.argmax(gaps))
    ax = E[:, i]; sw = R.T @ ax if False else ax @ R  # body->world: row-vector convention (USD) v_world = v_local @ R
    r = {"ext_mm": [round(e*1000, 1) for e in ext], "sym_axis_idx": i, "sym_local": np.round(ax, 4).tolist(), "start_world": np.round(sw, 3).tolist(),
         "start_tilt_from_up_deg": round(math.degrees(math.acos(min(1, abs(sw[2])))), 1)}
    if k in G["poses"]:
        gw = qmat(G["poses"][k][3:7]) @ ax; r["goal_world"] = np.round(gw, 3).tolist(); r["goal_tilt_from_up_deg"] = round(math.degrees(math.acos(min(1, abs(gw[2])))), 1)
    res[k] = r; print(k, r)
