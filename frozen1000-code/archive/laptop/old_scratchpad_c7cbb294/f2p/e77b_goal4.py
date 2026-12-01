"""e77b_goal4.py STAGED BASE_GOAL OUT.json SIDE LEANS [CLEAR=0.0005] [GAP=0] : fixer2p C5 goal (generalises fixer2m e77b_goal3.py).
SIDE -1: row starts flush on the -y wall (part_3 first); +1: starts flush on the +y wall. LEANS: comma list of 5 bin-frame lean
angles (deg) for part_3..7 in row order, + = top toward the start wall. Each part sits on the floor, centred across the compartment,
zero yaw, at the least overlap-free distance from its neighbour (collision hulls) + CLEAR + GAP (extra pitch, m). C4 copied."""
import json, sys, numpy as np
from pathlib import Path
from pxr import Usd, UsdGeom, UsdPhysics
from scipy.spatial.transform import Rotation as Rot
S = Path(sys.argv[1]); G = json.load(open(sys.argv[2])); side = int(sys.argv[4]); betas = [np.radians(float(b)) for b in sys.argv[5].split(",")]
CL = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0005; GAP = float(sys.argv[7]) if len(sys.argv) > 7 else 0.0; LEN = 0.1045
t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
B = {k: v["body_paths"][0] for k, v in t["native_object_bindings"].items() if v and v.get("body_paths")}
la = {c["pred_args"][0]: np.array(c["args"]["local_axis"], float) for c in tr["success"]["checks"] if c["measure"] == "upright" and "local_axis" in c["args"]}
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache(); O = np.array([0.0119, -0.175, 0.517])
u = np.array([0.0086, 0.9902, 0.1392]); u /= np.linalg.norm(u); w = np.array([0.001, -0.1392, 0.9902]); w /= np.linalg.norm(w); v = np.cross(u, w)
ud = -side * u   # row growth direction (away from the start wall)
def hull(nm):
    p = st.GetPrimAtPath(B[nm]); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p))); V = []
    for q in Usd.PrimRange(p):
        if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI) and UsdPhysics.CollisionAPI(q).GetCollisionEnabledAttr().Get() is not False:
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); V.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3])
    return np.vstack(V)
def rot_from_to(a_, b_):
    a_ = a_ / np.linalg.norm(a_); b_ = b_ / np.linalg.norm(b_); x = np.cross(a_, b_); c = a_ @ b_
    K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
def coords(P):   # (v, t above floor, d = distance from the start wall)
    s = P @ u + 0.0502; return np.c_[P @ v, P @ w + 0.0333, s if side < 0 else LEN - s]
def need(A, Bp, cell=0.003):
    ka = np.floor(A[:, :2] / cell).astype(int); kb = np.floor(Bp[:, :2] / cell).astype(int); da = {}; best = -1.0
    for key, s_ in zip(map(tuple, ka), A[:, 2]): da[key] = max(da.get(key, -1), s_)
    for (i, j), s_ in zip(map(tuple, kb), Bp[:, 2]):
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                if (i + di, j + dj) in da: best = max(best, da[(i + di, j + dj)] - s_)
    return best
row = ["part_3", "part_4", "part_5", "part_6", "part_7"]; prev = None; info = {}
for nm, beta in zip(row, betas):
    V = hull(nm); c = V.mean(0); l = la[nm] / np.linalg.norm(la[nm]); h = (V - c) @ l
    if h.max() < -h.min(): l = -l
    n_b = np.cos(beta) * ud + np.sin(beta) * w        # top toward the start wall by beta
    R = rot_from_to(l, n_b); Q = (V - c) @ R.T
    pos = 0.156 / v[0] * v
    for it in range(5):
        C = coords(Q + pos); pos = pos - (C[:, 1].min() - CL) * w
        C = coords(Q + pos)
        if prev is None: pos = pos - (C[:, 2].min() - CL) * ud
        else: pos = pos + (need(prev, C) + CL + GAP) * ud
    C = coords(Q + pos); prev = C
    org = pos - R @ c; G["poses"][nm] = [round(float(z), 5) for z in (O + org)] + [round(float(q), 6) for q in Rot.from_matrix(R).as_quat()]
    nw = R @ l; info[nm] = {"d_hull": [round(C[:, 2].min(), 4), round(C[:, 2].max(), 4)], "t_min": round(C[:, 1].min(), 4),
                            "lean_bin_deg": round(float(np.degrees(beta)), 1), "world_absz": round(float(abs(nw[2])), 3)}
info.update(side=side, leans=sys.argv[5], clear=CL, gap=GAP, row_end_d=round(prev[:, 2].max(), 4), compartment_len=LEN)
G["_fixer2p_goal4"] = info; G["_note"] = (G.get("_note", "") + f" | fixer2p goal4: C5 row side {side} leans {sys.argv[5]} gap {GAP}").strip(" |")
json.dump(G, open(sys.argv[3], "w"), indent=1); print(json.dumps(info))
