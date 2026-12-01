# fixer1ao 2026-11-14: 019ff5d7 spring_cord "beside the device" layout search (housing frame, device flat, label up).
# Continuation (homotopy) least squares over the 24 rigid segment poses: joint anchors closed, no penetration of the housing box,
# eyelet ring tube or label, no self contact, cord on/above the floor plane of the device and below its top, and a footprint box
# that is tightened step by step from the straight start pose towards the target. Small steps keep the cord threaded through the
# ring (ring penetration is penalised at every step, so the cord cannot pass through the tube).
# usage: cordbeside_1ao.py geo.npz start_cord.json out.json '{"x":[-60,44],"y":[-50,15.3],"steps":12}'
import sys, json, numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
G = np.load(sys.argv[1], allow_pickle=True); S0 = json.load(open(sys.argv[2])); OUT = sys.argv[3]; P = json.loads(sys.argv[4])
H = G["H"]; Hi = np.linalg.inv(H)
SM0 = [np.array(m) for m in S0["seg_local_M"]]
J = np.array(G["joints"], float); NJ = len(J)
# samples in each segment body frame (from the twin start pose)
SW = [np.asarray(s, float) for s in G["seg_samples"]]
SB = []
for i in range(24):
    Mw = np.asarray(G["seg_M"][i], float); Mi = np.linalg.inv(Mw)
    SB.append((Mi[:3, :3] @ SW[i].T).T + Mi[:3, 3])
def sub(a, n): idx = np.linspace(0, len(a) - 1, n).round().astype(int); return a[idx]
SBs = [sub(s, 28 if len(s) > 60 else 14) for s in SB]
RAD = 0.0008; box_lo = np.array([-.0315, -.0153, -.00621]); box_hi = -box_lo
RC = np.array([0.0351, 0.0, 0.0]); RR = 0.0053; RT = 0.00077
lab = (Hi[:3, :3] @ G["label_world"].T).T + Hi[:3, 3]
def lab_pen(X, e): return max(0.0, e - np.sqrt(((X[:, None] - lab[None]) ** 2).sum(-1)).min())
zf = -0.00621 + RAD + 0.0002  # floor: wire centre above the bench plane the housing rests on
zt = float(P.get("ztop", 0.0075))
cent = [SM0[i][:3, :3] @ SBs[i].mean(0) + SM0[i][:3, 3] for i in range(24)]
pairs = [(i, j) for i in range(24) for j in range(i + 2, 24) if not (i == 0 and j == 23)]
def poses(x):
    out = []
    for i in range(24):
        R = Rot.from_rotvec(x[6 * i:6 * i + 3]).as_matrix(); t = x[6 * i + 3:6 * i + 6]
        T = np.eye(4); T[:3, :3] = R; T[:3, 3] = cent[i] + t - R @ cent[i]; out.append(T @ SM0[i])
    return out
def pts(M, i, full=False):
    s = SB[i] if full else SBs[i]; return (M[:3, :3] @ s.T).T + M[:3, 3]
def box_pen(X, lo, hi, e):
    ins = np.all((X > lo - e) & (X < hi + e), 1)
    d = np.minimum(X - (lo - e), (hi + e) - X).min(1); return np.where(ins, d, 0.0)
def resid(x, fp, x_prev, full=False):
    M = poses(x); r = []
    for k in range(NJ):
        a, b = int(J[k, 0]), int(J[k, 1])
        pa = M[a][:3, :3] @ J[k, 2:5] + M[a][:3, 3]; pb = M[b][:3, :3] @ J[k, 5:8] + M[b][:3, 3]
        r.extend((pa - pb) * 1000 * 30)
    X = [pts(M[i], i, full) for i in range(24)]
    for i in range(24):
        Xi = X[i]
        r.append(box_pen(Xi, box_lo, box_hi, RAD + 0.0004).max() * 1000 * 20)
        dxy = np.linalg.norm(Xi[:, :2] - RC[:2], axis=1); dt = np.sqrt((dxy - RR) ** 2 + Xi[:, 2] ** 2)
        r.append(max(0.0, (RT + RAD + 0.0001 - dt.min())) * 1000 * 20 if i not in (0, 23) else max(0.0, (RT + RAD - 0.0004 - dt.min())) * 1000 * 20)
        r.append(lab_pen(Xi, RAD + 0.0005) * 1000 * 20)
        r.append(max(0.0, zf - Xi[:, 2].min()) * 1000 * 10)
        r.append(max(0.0, Xi[:, 2].max() - zt) * 1000 * 5)
        r.append(max(0.0, fp[0] - Xi[:, 0].min()) * 1000 * 5); r.append(max(0.0, Xi[:, 0].max() - fp[1]) * 1000 * 5)
        r.append(max(0.0, fp[2] - Xi[:, 1].min()) * 1000 * 5); r.append(max(0.0, Xi[:, 1].max() - fp[3]) * 1000 * 5)
    for i, j in pairs:
        d = np.sqrt(((X[i][:, None] - X[j][None]) ** 2).sum(-1)).min()
        r.append(max(0.0, 2 * RAD + 0.0004 - d) * 1000 * 20)
    r.extend((x - x_prev) * np.r_[[0.3] * 3, [300] * 3][None].repeat(24, 0).ravel() * 0.1)
    return np.array(r)
def report(x, tag):
    M = poses(x); X = [pts(M[i], i, True) for i in range(24)]; A = np.concatenate(X)
    gaps = []
    for k in range(NJ):
        a, b = int(J[k, 0]), int(J[k, 1])
        gaps.append(np.linalg.norm((M[a][:3, :3] @ J[k, 2:5] + M[a][:3, 3]) - (M[b][:3, :3] @ J[k, 5:8] + M[b][:3, 3])))
    bp = box_pen(A, box_lo, box_hi, RAD).max()
    dxy = np.linalg.norm(A[:, :2] - RC[:2], axis=1); dt = np.sqrt((dxy - RR) ** 2 + A[:, 2] ** 2); rp = max(0.0, RT + RAD - dt.min())
    sm = min(np.sqrt(((X[i][:, None] - X[j][None]) ** 2).sum(-1)).min() for i, j in pairs)
    lp = lab_pen(A, RAD)
    Z = np.concatenate([A, [box_lo, box_hi], lab])
    print(tag, "gap_max_mm %.3f box_pen %.2f ring_pen %.2f label_pen %.2f self_min %.2f" % (1000 * max(gaps), 1000 * bp, 1000 * rp, 1000 * lp, 1000 * sm),
          "cord bbox", np.round(A.min(0) * 1000, 1), np.round(A.max(0) * 1000, 1), "assembly size", np.round((Z.max(0) - Z.min(0)) * 1000, 1), flush=True)
    return M
x = np.zeros(144)
M0 = poses(x); A0 = np.concatenate([pts(M0[i], i, True) for i in range(24)])
fp0 = np.array([A0[:, 0].min(), A0[:, 0].max(), A0[:, 1].min(), A0[:, 1].max()]) + np.array([-.002, .002, -.002, .002])
tgt = np.array([P["x"][0], P["x"][1], P["y"][0], P["y"][1]]) / 1000.0
report(x, "START")
n = int(P.get("steps", 12))
for s in range(1, n + 1):
    fp = fp0 + (tgt - fp0) * s / n
    res = least_squares(resid, x, args=(fp, x.copy()), method="trf", x_scale=np.r_[[0.05] * 3, [0.005] * 3][None].repeat(24, 0).ravel(),
                        max_nfev=int(P.get("nfev", 60)), diff_step=1e-4)
    x = res.x; report(x, "STEP %d fp_mm %s cost %.3g" % (s, np.round(fp * 1000, 1), res.cost))
for k in range(int(P.get("polish", 2))):
    res = least_squares(resid, x, args=(tgt, x.copy()), method="trf", max_nfev=int(P.get("nfev", 60)), diff_step=1e-4,
                        x_scale=np.r_[[0.05] * 3, [0.005] * 3][None].repeat(24, 0).ravel())
    x = res.x; report(x, "POLISH %d cost %.3g" % (k, res.cost))
M = report(x, "FINAL")
json.dump({"seg_local_M": [m.tolist() for m in M], "params": {"beside_1ao": P, "start": S0.get("params")}}, open(OUT, "w"))
