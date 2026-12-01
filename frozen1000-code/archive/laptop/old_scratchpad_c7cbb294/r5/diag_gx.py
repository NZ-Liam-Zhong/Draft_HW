import json, sys, numpy as np
d = sys.argv[1]
g = json.load(open(d + "/goal_GATE_FAILED.json"))
W = np.load(d + "/plastic_bag_points.npy")
c0 = W.mean(0); w, v = np.linalg.eigh((W - c0).T @ (W - c0)); n = v[:, 0] * np.sign(v[2, 0]); e1 = v[:, 2]; e2 = np.cross(n, e1)
B = np.stack([e1, e2, n], 1); L = (W - c0) @ B
print("film uv extent", np.round(L.min(0), 3), np.round(L.max(0), 3), "h pct", np.round(np.percentile(L[:, 2], [1, 25, 50, 75, 99]), 4))
for k in sorted(g["poses"]):
    if not k.startswith("metal"): continue
    p = (np.array(g["poses"][k][:3]) - c0) @ B
    rel = L - p; lat = np.linalg.norm(rel[:, :2], axis=1); near = rel[lat < 0.012, 2]
    print(k, "uv", np.round(p, 4), "above", int((near > 0).sum()), "below", int((near < 0).sum()))
# rest-shape-like layer coverage: points near the max h vs min h by uv
hi = L[:, 2] > np.median(L[:, 2])
print("upper-half points uv range", np.round(L[hi, :2].min(0), 3), np.round(L[hi, :2].max(0), 3), "n", hi.sum())
