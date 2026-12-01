# fixer1ak: for a packed goal json, per inner bag: collection-bag film points above/below its centroid within r (lateral, along n)
import json, sys, numpy as np
g = json.load(open(sys.argv[1])); outer = sys.argv[2]; inners = sys.argv[3].split(","); r = float(sys.argv[4]) if len(sys.argv) > 4 else .0159
dp = g["deformable_points"]
def P(k):
    v = dp[k]
    if "points" in v: return np.asarray(v["points"], float).reshape(-1, 3)
    import os; return np.load(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), v["file"])).astype(float).reshape(-1, 3)
B = P(outer); c = B.mean(0); w, V = np.linalg.eigh((B - c).T @ (B - c)); n = V[:, 0] * np.sign(V[2, 0])
print(outer, "box", B.min(0).round(4), B.max(0).round(4), "n", n.round(3))
for k in inners:
    X = P(k); x = X.mean(0); rel = B - x; al = rel @ n; lat = np.linalg.norm(rel - np.outer(al, n), axis=1)
    for rr in (r, .025, .04):
        near = al[lat <= rr]; print(k, "r", rr, "above", int((near > 0).sum()), "below", int((near < 0).sum()), "above_heights_mm", np.sort(near[near > 0] * 1000).round(1)[:6])
    print("  ", k, "box", X.min(0).round(4), X.max(0).round(4), "centroid", x.round(4))
    # outer film within the inner bag's xy footprint: z distribution
    m = (B[:, 0] > X[:, 0].min()) & (B[:, 0] < X[:, 0].max()) & (B[:, 1] > X[:, 1].min()) & (B[:, 1] < X[:, 1].max())
    print("   outer pts over footprint", int(m.sum()), "z hist", np.histogram(B[m, 2], bins=6)[0].tolist(), np.histogram(B[m, 2], bins=6)[1].round(4).tolist())
