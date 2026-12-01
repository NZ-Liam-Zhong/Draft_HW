# fixer1ao: Gauss linking number of the spring_cord closed curve (element samples in chain order) with the eyelet ring circle.
# usage: link_1ao.py geo.npz cord.json [cord.json ...]   (|Lk| = 1 means the cord is still threaded through the eyelet)
import sys, json, numpy as np
G = np.load(sys.argv[1], allow_pickle=True)
def curve(C):
    X = []
    for i, Ml in enumerate(C["seg_local_M"]):
        Mw = np.asarray(G["seg_M"][i], float); B = np.linalg.inv(Mw); s = np.asarray(G["seg_samples"][i], float)
        sb = (B[:3, :3] @ s.T).T + B[:3, 3]; Ml = np.array(Ml); X.append((Ml[:3, :3] @ sb.T).T + Ml[:3, 3])
    return np.concatenate(X)
t = np.linspace(0, 2 * np.pi, 721)[:-1]; R = np.stack([0.0351 + 0.0053 * np.cos(t), 0.0053 * np.sin(t), 0 * t], 1)
def lk(A, B):
    dA = np.roll(A, -1, 0) - A; dB = np.roll(B, -1, 0) - B; mA = A + dA / 2; mB = B + dB / 2
    r = mA[:, None] - mB[None]; n = np.linalg.norm(r, axis=-1) ** 3
    return float((np.einsum("ijk,ijk->ij", r, np.cross(dA[:, None], dB[None])) / n).sum() / (4 * np.pi))
for f in sys.argv[2:]:
    X = curve(json.load(open(f))); print(f, "samples", len(X), "max step mm %.2f" % (1000 * np.linalg.norm(np.diff(X, axis=0), axis=1).max()), "Lk %.3f" % lk(X, R))
