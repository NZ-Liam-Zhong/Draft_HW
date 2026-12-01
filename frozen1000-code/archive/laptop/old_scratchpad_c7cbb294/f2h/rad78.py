import json, sys, numpy as np
d = json.load(open(sys.argv[1])); AX = json.load(open(sys.argv[2])); out = {}
for k, v in sorted(d.items()):
    P = np.array(v["P"]); a = np.array(AX[k]); c0 = P.mean(0)
    # refine axis point: per-slice centroids fitted line
    t = (P - c0) @ a; Q = P - np.outer(t, a); e = np.linspace(t.min(), t.max(), 9); cs = []
    for j in range(8):
        m = (t >= e[j]) & (t <= e[j + 1])
        if m.sum() > 5: cs.append(Q[m].mean(0))
    c = np.mean(cs, 0); r = np.linalg.norm((P - c) - np.outer((P - c) @ a, a), axis=1); t = (P - c) @ a
    prof = [round(1000 * float(np.max(r[(t >= e2) & (t <= e2 + (t.max() - t.min()) / 10)], initial=0)), 1) for e2 in np.linspace(t.min(), t.max(), 11)[:-1]]
    print(k, "axis pt", c.round(4).tolist(), "t range %.3f..%.3f" % (t.min(), t.max()), "radius profile narrow->lid (mm)", prof)
    out[k] = {"axis": AX[k], "c": c.round(5).tolist(), "tmin": round(float(t.min()), 4), "tmax": round(float(t.max()), 4), "prof": prof}
json.dump(out, open(sys.argv[3], "w"), indent=1)
