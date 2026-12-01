"""revaxis.py CONT.json : axis of revolution of each container's visual mesh (direction whose slices are most circular),
signed narrow end -> lid (fixer2h)."""
import json, sys, numpy as np
d = json.load(open(sys.argv[1])); res = {}
g = np.random.default_rng(0)
def score(P, v, ns=8):
    v = v / np.linalg.norm(v); t = P @ v; Q = P - np.outer(t, v); edges = np.linspace(t.min(), t.max(), ns + 1); s = 0; n = 0
    for k in range(ns):
        m = (t >= edges[k]) & (t <= edges[k + 1])
        if m.sum() < 6: continue
        r = np.linalg.norm(Q[m] - Q[m].mean(0), axis=1); s += r.std() * m.sum(); n += m.sum()
    return s / max(n, 1)
for k, v in sorted(d.items()):
    P = np.array(v["P"]); P = P - P.mean(0)
    # fibonacci hemisphere
    N = 4000; i = np.arange(N) + 0.5; phi = np.arccos(1 - i / N); th = np.pi * (1 + 5 ** 0.5) * i
    D = np.c_[np.cos(th) * np.sin(phi), np.sin(th) * np.sin(phi), np.cos(phi)]
    sc = np.array([score(P, u) for u in D]); best = D[sc.argmin()]
    for _ in range(3):   # local refine
        C = best + 0.03 * g.normal(size=(400, 3)); C /= np.linalg.norm(C, axis=1)[:, None]; cs = np.array([score(P, u) for u in C])
        if cs.min() < score(P, best): best = C[cs.argmin()]
    t = P @ best; r = np.linalg.norm(P - np.outer(t, best), axis=1); lo, hi = np.quantile(t, [1 / 3, 2 / 3])
    if r[t >= hi].mean() < r[t <= lo].mean(): best = -best
    t = P @ best; print(k, best.round(4).tolist(), "score %.4f" % score(P, best), "len %.3f" % np.ptp(t)); res[k] = best.round(4).tolist()
json.dump(res, open(sys.argv[1].replace(".json", "_axes.json"), "w"))
