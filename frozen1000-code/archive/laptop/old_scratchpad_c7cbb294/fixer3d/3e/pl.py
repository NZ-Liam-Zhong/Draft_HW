# pl.py OUT GOALDIR BAG CASEKEY PNG : side views (x-z and y-z) of bag points + case base/lid origins over time
import numpy as np, sys, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
o, gd, bag, ck, png = sys.argv[1:6]
D = np.load(o + "/dump3e.npz"); t = D["t"]; P = D["P_" + bag]
B = {k[2:].replace("|", "/"): D[k] for k in D.files if k.startswith("B_") and ck in k}
ts = [0, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0]
fig, ax = plt.subplots(2, len(ts), figsize=(4 * len(ts), 7))
n = 340 if P.shape[1] == 642 else P.shape[1] // 2
c = P[0].mean(0)
for j, tt in enumerate(ts):
    i = int(np.argmin(abs(t - tt)))
    for r, (k, lab) in enumerate(((0, "x"), (1, "y"))):
        a = ax[r, j]; Q = P[i]
        sel = abs(Q[:, 1 - k] - c[1 - k]) < 0.006
        a.scatter(Q[:n][sel[:n], k], Q[:n][sel[:n], 2], s=6, c="r"); a.scatter(Q[n:][sel[n:], k], Q[n:][sel[n:], 2], s=6, c="b")
        for nm, X in B.items():
            if len(X) > i: a.plot(X[i, k], X[i, 2], "k^" if "lid" in nm else ("ks" if "base" in nm else "g*"))
        a.axhline(float(sys.argv[6]) if len(sys.argv) > 6 else 0.7544, lw=.5)
        a.set_title(f"t={t[i]:.2f} {lab}-z"); a.set_ylim(0.745, 0.80)
plt.tight_layout(); plt.savefig(png, dpi=60)
