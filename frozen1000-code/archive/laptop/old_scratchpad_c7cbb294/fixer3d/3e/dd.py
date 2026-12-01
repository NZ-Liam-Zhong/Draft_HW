# dd.py OUTDIR GOALDIR : summarize dump3e.npz (bag point evolution vs written goal, rigid motion)
import numpy as np, sys, json, os
o, gd = sys.argv[1], sys.argv[2]
D = np.load(o + "/dump3e.npz"); t = D["t"]; g = json.load(open(gd + "/goal.json"))
print("t samples", len(t), t[0], t[-1])
for k in sorted(D.files):
    if not k.startswith("P_"): continue
    nm = k[2:]; P = D[k]; G = np.load(gd + "/" + g["deformable_points"][nm]["file"])
    n = len(G) // 2 if len(G) != 642 else 340
    for i in (0, 1, 2, len(t) // 4, len(t) // 2, len(t) - 1):
        d = P[i] - G
        print(f" {nm} t={t[i]:.2f} |d| med {np.median(np.linalg.norm(d,axis=1))*1e3:.1f} max {np.linalg.norm(d,axis=1).max()*1e3:.1f} mm  mean d {np.round(d.mean(0)*1e3,1)}  top z {P[i][:n,2].mean():.4f} bot z {P[i][n:,2].mean():.4f} zmin {P[i][:,2].min():.4f}")
    # where does drift after settle concentrate
    i5 = int(np.searchsorted(t, 0.5)); dd = np.linalg.norm(P[-1] - P[i5], axis=1)
    top = np.argsort(-dd)[:8]
    print("   drift after 0.5s p95 %.1f mm; worst verts" % (np.quantile(dd, .95) * 1e3), top.tolist(), "goal xyz of worst", np.round(G[top[:3]], 4).tolist(), "end", np.round(P[-1][top[:3]], 4).tolist())
for k in sorted(D.files):
    if k.startswith("R_") and ("case" in k.lower() or "Asset" in k or "ring" in k) :
        s = "S_" + k[2:]
        print(k[2:].replace("|", "/"), "end", np.round(D[k], 4), "settle", np.round(D[s], 4) if s in D.files else None)
