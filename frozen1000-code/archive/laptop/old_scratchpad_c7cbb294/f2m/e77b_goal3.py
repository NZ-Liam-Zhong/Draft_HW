"""e77b_goal3.py STAGED BASE_GOAL OUT.json BETA_DEG [CLEAR=0.0005] : fixer2m C5 goal = the source arrangement (frame t=118 s): a nested
row of part_3..7 all leaning downhill (top toward the -y wall) by BETA in the bin frame, part_3 flush on the -y wall, each part on the
floor and parallel to its neighbour at the least overlap-free pitch + CLEAR (collision hulls). Other poses (C4) copied from BASE_GOAL."""
import json, sys, numpy as np
from pathlib import Path
from pxr import Usd, UsdGeom, UsdPhysics
from scipy.spatial.transform import Rotation as Rot
S = Path(sys.argv[1]); G = json.load(open(sys.argv[2])); beta = np.radians(float(sys.argv[4])); CL = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0005
t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
B = {k: v["body_paths"][0] for k, v in t["native_object_bindings"].items() if v and v.get("body_paths")}
la = {c["pred_args"][0]: np.array(c["args"]["local_axis"], float) for c in tr["success"]["checks"] if c["measure"] == "upright" and "local_axis" in c["args"]}
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache(); O = np.array([0.0119, -0.175, 0.517])
u = np.array([0.0086, 0.9902, 0.1392]); u /= np.linalg.norm(u); w = np.array([0.001, -0.1392, 0.9902]); w /= np.linalg.norm(w); v = np.cross(u, w)
n_b = np.cos(beta) * u + np.sin(beta) * w
def hull(nm):
    p = st.GetPrimAtPath(B[nm]); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p))); V = []
    for q in Usd.PrimRange(p):
        if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI) and UsdPhysics.CollisionAPI(q).GetCollisionEnabledAttr().Get() is not False:
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); V.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3])
    return np.vstack(V)
def rot_from_to(a_, b_):
    a_ = a_ / np.linalg.norm(a_); b_ = b_ / np.linalg.norm(b_); x = np.cross(a_, b_); c = a_ @ b_
    K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
def coords(P): return np.c_[P @ v, P @ w + 0.0333, P @ u + 0.0502]   # (v, t above floor, s from -y wall)
def need(A, Bp, cell=0.003):
    ka = np.floor(A[:, :2] / cell).astype(int); kb = np.floor(Bp[:, :2] / cell).astype(int); da = {}; best = -1.0
    for key, s_ in zip(map(tuple, ka), A[:, 2]): da[key] = max(da.get(key, -1), s_)
    for (i, j), s_ in zip(map(tuple, kb), Bp[:, 2]):
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                if (i + di, j + dj) in da: best = max(best, da[(i + di, j + dj)] - s_)
    return best
row = ["part_3", "part_4", "part_5", "part_6", "part_7"]; prev = None; info = {}
for nm in row:
    V = hull(nm); c = V.mean(0); l = la[nm] / np.linalg.norm(la[nm]); h = (V - c) @ l
    if h.max() < -h.min(): l = -l
    R = rot_from_to(l, n_b); Q = (V - c) @ R.T                      # bin-body offsets from the centroid
    pos = 0.156 * v / v[0] * 0 + np.array([0.156, 0, 0])               # start at x = 0.156 (C5 centre)
    pos = pos - (pos @ u) * u - (pos @ w) * w + (pos @ v) * v * 0 + 0.156 * np.array([1, 0, 0]) * 0
    pos = 0.156 / v[0] * v                                               # on the C5 mid-plane
    for it in range(4):
        C = coords(Q + pos); pos = pos - (C[:, 1].min() - CL) * w        # onto the floor
        C = coords(Q + pos)
        if prev is None: pos = pos - (C[:, 2].min() - CL) * u            # flush on the -y wall
        else: pos = pos + (need(prev, C) + CL) * u
    C = coords(Q + pos); prev = C
    org = pos - R @ c; G["poses"][nm] = [round(float(z), 5) for z in (O + org)] + [round(float(q), 6) for q in Rot.from_matrix(R).as_quat()]
    info[nm] = {"s_hull": [round(C[:, 2].min(), 4), round(C[:, 2].max(), 4)], "t_min": round(C[:, 1].min(), 4), "x": round(float(pos[0]), 4),
                "world_lean_deg": round(float(np.degrees(np.arcsin(abs((R @ l)[2])))), 1)}
info["beta_bin_deg"] = float(sys.argv[4]); info["row_end_s"] = round(prev[:, 2].max(), 4); info["compartment_len_s"] = 0.104
G["_fixer2m_goal3"] = info; G["_note"] = (G.get("_note", "") + f" | fixer2m goal3: C5 leaning nested row beta {sys.argv[4]} deg (source t=118 s)").strip(" |")
json.dump(G, open(sys.argv[3], "w"), indent=1); print(json.dumps(info))
