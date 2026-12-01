# fixer1an 2026-11-14: 019ff5d7 spring_cord re-pose in the housing frame (device flat, label up).
# The cord stays threaded: (1) rigid turn about the eyelet ring's own axis (local z through the ring centre; the ring maps
# onto itself, the cord stays through its hole), (2) rigid swing about the ring tube's tangent at the point the loop hangs
# on (a chain link swinging on its ring), (3) optional folds: a sub-chain turned about the line through two joint anchors
# (one on each strand), so both joints stay exactly connected. Reports collisions vs the housing colliders, self-overlap,
# anchor gaps and the footprint; writes seg poses (housing frame) for the goal builder.
import sys, json, numpy as np
from scipy.spatial.transform import Rotation as Rot
G = np.load(sys.argv[1], allow_pickle=True)
P = json.loads(sys.argv[2])  # {"psi": deg, "phi": deg, "folds": [[jA, jB, deg], ...], "out": path}
H = G["H"]; Hi = np.linalg.inv(H)
def loc(M):  # world 4x4 -> housing-local 4x4
    return Hi @ M
SM = [loc(m) for m in G["seg_M"]]
SS = [ (Hi[:3, :3] @ np.asarray(s, float).T).T + Hi[:3, 3] for s in G["seg_samples"]]
J = G["joints"]
RC = np.array([0.0351, 0.0, 0.0]); RR = 0.0053  # ring centre / tube centreline radius (asset)
def T_about(axis_pt, axis_dir, deg):
    R = Rot.from_rotvec(np.radians(deg) * axis_dir / np.linalg.norm(axis_dir)).as_matrix()
    T = np.eye(4); T[:3, :3] = R; T[:3, 3] = axis_pt - R @ axis_pt; return T
def apply(T, idx):
    for i in idx:
        SM[i] = T @ SM[i]; SS[i] = (T[:3, :3] @ SS[i].T).T + T[:3, 3]
def anchor(j, side):
    a, b = int(J[j][0]), int(J[j][1]); lp = J[j][2:5] if side == 0 else J[j][5:8]; s = a if side == 0 else b
    return (SM[s] @ np.array([*lp, 1.0]))[:3]
ALL = list(range(24))
psi, phi = float(P.get("psi", 0)), float(P.get("phi", 0))
apply(T_about(RC, np.array([0, 0, 1.0]), psi), ALL)
c = RC + RR * np.array([np.cos(np.radians(psi)), np.sin(np.radians(psi)), 0]); t = np.array([-np.sin(np.radians(psi)), np.cos(np.radians(psi)), 0])
if "contact" in P: c = np.array(P["contact"]); 
apply(T_about(c, t, phi), ALL)
# joints list index by (a,b)
jidx = {(int(J[k][0]), int(J[k][1])): k for k in range(len(J))}
if "align" in P:  # rigid turn about the ring hole crossing: band long axis -> horizontal at alpha (deg from -y toward +x), band plane flat
    piv = np.array(P["align"].get("pivot", [0.0337, -0.0029, 0.0])); al = np.radians(P["align"]["alpha"]); tilt = np.radians(P["align"].get("tilt", 0.0))
    jidx0 = {(int(J[k][0]), int(J[k][1])): k for k in range(len(J))}
    A_, B_, U_ = anchor(jidx0[(0, 1)], 0), anchor(jidx0[(22, 23)], 0), anchor(jidx0[(11, 12)], 0)
    u0 = U_ - (A_ + B_) / 2; u0 /= np.linalg.norm(u0); w0 = (B_ - A_) - ((B_ - A_) @ u0) * u0; w0 /= np.linalg.norm(w0)
    u1 = np.array([np.sin(al), -np.cos(al), 0.0]); u1 = Rot.from_rotvec(tilt * np.cross(u1, [0, 0, 1.0])).apply(u1)
    w1 = np.array([np.cos(al), np.sin(al), 0.0]) * float(P["align"].get("wsign", 1))
    w1 = w1 - (w1 @ u1) * u1; w1 /= np.linalg.norm(w1)
    R = np.stack([u1, w1, np.cross(u1, w1)], 1) @ np.stack([u0, w0, np.cross(u0, w0)], 1).T
    T = np.eye(4); T[:3, :3] = R; T[:3, 3] = piv - R @ piv; apply(T, ALL)
    print("ALIGN band anchors z mm", [round(1000 * float(anchor(jidx0[k], 0)[2]), 1) for k in ((0, 1), (22, 23), (5, 6), (17, 18), (11, 12))])
for p1, p2, deg in P.get("swings", []):  # rigid swing of the whole cord about the line p1->p2 (housing frame, m)
    p1, p2 = np.array(p1), np.array(p2); apply(T_about(p1, p2 - p1, deg), ALL)
for fa, fb, deg, *rest in P.get("folds", []):
    # fold: segments strictly between joint fa=(a,a+1) on strand 1 and joint fb=(b,b+1) on strand 2 (a+1..b) turn about
    # the line anchor(fa) -> anchor(fb)
    ka, kb = jidx[(fa, fa + 1)], jidx[(fb, fb + 1)]
    pA, pB = anchor(ka, 0), anchor(kb, 0)
    apply(T_about(pA, pB - pA, deg), list(range(fa + 1, fb + 1)))
    print("FOLD", fa, fb, deg, "axis", np.round(pA * 1000, 1), np.round(pB * 1000, 1))
gaps = [float(np.linalg.norm(anchor(k, 0) - anchor(k, 1))) for k in range(len(J))]
X = np.concatenate(SS)
rad = 0.0008
box_lo, box_hi = np.array([-.0315, -.0153, -.00621]), np.array([.0315, .0153, .00621])
inbox = np.all((X > box_lo - rad) & (X < box_hi + rad), axis=1)
# ring: tube of radius .00077 (cube half) around the circle of radius RR in z=0
dxy = np.linalg.norm(X[:, :2] - RC[:2], axis=1); dt = np.sqrt((dxy - RR) ** 2 + X[:, 2] ** 2)
inring = dt < 0.00077 + rad
dep_box = np.where(inbox, np.min(np.minimum(X - (box_lo - rad), (box_hi + rad) - X), axis=1), 0)
print("box penetration max mm", round(1000 * float(dep_box.max()), 2), "ring penetration max mm", round(1000 * float(np.where(inring, 0.00077 + rad - dt, 0).max()), 2),
      "pen samples by seg", sorted({int(np.searchsorted(np.cumsum([len(s) for s in SS]), k, side='right')) for k in np.flatnonzero(inbox | inring)}))
# self overlap between non-adjacent segments (closed loop)
selfhit = 0; worst = 1
for i in range(24):
    for j in range(i + 2, 24):
        if i == 0 and j == 23: continue
        d = np.sqrt(((SS[i][:, None, :] - SS[j][None]) ** 2).sum(-1)).min()
        worst = min(worst, d)
        if d < 2 * rad: selfhit += 1
lab = (Hi[:3, :3] @ G["label_world"].T).T + Hi[:3, 3]
print("PARAMS", P)
print("anchor_gap_max_mm", round(1000 * max(gaps), 3), "in_box", int(inbox.sum()), "in_ring", int(inring.sum()), "self_pairs<1.6mm", selfhit, "self_min_mm", round(1000 * worst, 2))
dl = np.sqrt(((lab[:, None, :] - X[None]) ** 2).sum(-1)); print("label-cord min dist mm", round(1000 * float(dl.min()), 2), "label pts <1.5mm", int((dl.min(1) < .0015).sum()))
lo, hi = X.min(0), X.max(0)
print("cord local bbox mm", np.round(lo * 1000, 1), np.round(hi * 1000, 1))
A = np.concatenate([X, np.array([box_lo, box_hi]), lab])
print("assembly bbox mm", np.round(A.min(0) * 1000, 1), np.round(A.max(0) * 1000, 1), "size", np.round((A.max(0) - A.min(0)) * 1000, 1))
if P.get("out"):
    json.dump({"seg_local_M": [m.tolist() for m in SM], "params": P}, open(P["out"], "w"))
