"""e77b_goal2.py STAGED OUT.json [PITCH] [C4SHIFT] [C5_T] : fixer2l goal (ruling 2b: a nested row from the downhill wall).
The bin (asset_0008, world-aligned) is one collision box tilted 8 deg about x: floor normal w=(0,-0.139,0.990), row axis u=(0,0.990,0.139)
(uphill +y). Floor top w.p=-0.0333, inner -y wall u.p=-0.0512 (bin body frame). Parts: thin axis (+h, rim side) along +u, so every part
is parallel to the downhill wall (lean 8 deg in world, as the compartment's own walls). Nested coaxial pitch from the part profile
(body-to-body faces 14.2 mm) + clearance. C5: part_3..7 from the -y wall. C4: part_1/2 from the -y wall, standing on the fallen pile disc."""
import json, sys, numpy as np
from pathlib import Path
from pxr import Usd, UsdGeom, UsdPhysics
S = Path(sys.argv[1]); pitch = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0146
c4lift = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0   # C4 shift along the row (m)
t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
B = {k: v["body_paths"][0] for k, v in t["native_object_bindings"].items() if v and v.get("body_paths")}
la = {c["pred_args"][0]: np.array(c["args"]["local_axis"], float) for c in tr["success"]["checks"] if c["measure"] == "upright" and "local_axis" in c["args"] and not c["args"].get("world_axis")}
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache()
Mb = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(B["yellow_bin_1"]))); O = Mb[3, :3]
a = np.radians(8.0); u = np.array([0, np.cos(a), np.sin(a)]); w = np.array([0, -np.sin(a), np.cos(a)]); ex = np.array([1.0, 0, 0])
def centroid(path):
    p = st.GetPrimAtPath(path); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p))); V = []
    for q in Usd.PrimRange(p):
        if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI):
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); V.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3])
    V = np.vstack(V); return V.mean(0), V
def rot_from_to(a_, b_):
    a_ = a_ / np.linalg.norm(a_); b_ = b_ / np.linalg.norm(b_); v = np.cross(a_, b_); c = a_ @ b_
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
def quat(R):
    w_ = np.sqrt(max(0, 1 + np.trace(R))) / 2; x = (R[2, 1] - R[1, 2]) / (4 * w_); y = (R[0, 2] - R[2, 0]) / (4 * w_); z = (R[1, 0] - R[0, 1]) / (4 * w_)
    return [x, y, z, w_]   # xyzw
P = {}; info = {}
# exact bin planes (collision triangles): inner -y wall n.p = -0.0502, n = (0.0086, 0.9902, 0.1392); floor top m.p = -0.0333, m = (0.001, -0.1392, 0.9902)
u = np.array([0.0086, 0.9902, 0.1392]); u /= np.linalg.norm(u); w = np.array([0.001, -0.1392, 0.9902]); w /= np.linalg.norm(w); v = np.cross(u, w); v /= np.linalg.norm(v)
def bodyp(x, s, tt):   # s = distance from the inner -y wall along u, tt = height above the floor along w, at body x
    b = (s - 0.0502) * u + (tt - 0.0333) * w; return b + v * (x - b[0]) / v[0]
def place(nm, x, s, tt):
    c, V = centroid(B[nm]); l = la[nm] / np.linalg.norm(la[nm]); h = (V - c) @ l
    if h.max() < -h.min(): l = -l   # +h = the rim side
    R = rot_from_to(l, u); org = bodyp(x, s, tt) - R @ c
    P[nm] = [round(float(z), 5) for z in (O + org)] + [round(float(q), 6) for q in quat(R)]
    info[nm] = {"s": round(s, 4), "t": round(tt, 4), "x": x}
T5 = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0280
MARGIN = pitch   # with PITCH < 0.005 it is the clearance added to the measured pairwise pitch
def local(nm):
    c, V = centroid(B[nm]); l = la[nm] / np.linalg.norm(la[nm]); h = (V - c) @ l
    if h.max() < -h.min(): l = -l
    q = (V - c) @ rot_from_to(l, u).T; return np.c_[q @ v, q @ w, q @ u]
def need(a_, b_, cell=0.005):   # least pitch (along u) so that part b_ placed uphill of a_ does not overlap it, per (v, w) cell
    A, Bq = local(a_), local(b_); best = 0.0
    ka = np.floor(A[:, :2] / cell).astype(int); kb = np.floor(Bq[:, :2] / cell).astype(int)
    da = {}
    for (i, j), s_ in zip(map(tuple, ka), A[:, 2]): da[(i, j)] = max(da.get((i, j), -1), s_)
    for (i, j), s_ in zip(map(tuple, kb), Bq[:, 2]):
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                if (i + di, j + dj) in da: best = max(best, da[(i + di, j + dj)] - s_)
    return best
row5 = ["part_3", "part_4", "part_5", "part_6", "part_7"]; s5 = [0.0092]
for a_, b_ in zip(row5, row5[1:]): s5.append(s5[-1] + need(a_, b_) + MARGIN)
info["pitch_C5"] = [round(b - a, 4) for a, b in zip(s5, s5[1:])]
for nm, s_ in zip(row5, s5): place(nm, 0.156, s_, T5)
# C4: on the fallen pile disc (asset_0009), whose top (height above the floor) by s: measured from its collision points
FT = [(0.000, 0.0145), (0.008, 0.0155), (0.012, 0.0168), (0.016, 0.0168), (0.020, 0.0182), (0.024, 0.0184), (0.028, 0.0192), (0.032, 0.0213), (0.036, 0.0213), (0.040, 0.0228), (0.044, 0.0228)]
def top(s0, s1): return max(t for s, t in FT if s0 - 0.004 <= s <= s1)
p12 = need("part_1", "part_2") + MARGIN; info["pitch_C4"] = round(p12, 4)
c4s = [0.0092 + c4lift, 0.0092 + c4lift + p12]
for nm, s, rr in zip(["part_1", "part_2"], c4s, [0.0317, 0.0309]):
    place(nm, 0.078, s, top(s - 0.009, s + 0.009) + rr + 0.001)
json.dump({"poses": P, "joints": {}, "mechanisms": {}, "_fixer2l": info}, open(sys.argv[2], "w"), indent=1); print(json.dumps(info))
