# fixer1ak: 39fc packed goal: per pouch x-extent in height bands vs the neighbouring stock faces
import json, sys, os, numpy as np
g = json.load(open(sys.argv[1])); dp = g["deformable_points"]
def P(k):
    v = dp[k]
    if "points" in v: return np.asarray(v["points"], float).reshape(-1, 3)
    return np.load(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), v["file"])).astype(float).reshape(-1, 3)
FACES = [(.5206, .5933), (.5206, .5933), (.6206, .6683), (.6956, .7433), (.7706, .8200)]
for k in range(5):
    X = P(f"pouch_{k+1}"); lo, hi = FACES[k]; out = []
    for z0 in (.76, .80, .86, .92):
        m = (X[:, 2] >= z0) & (X[:, 2] < z0 + .04)
        if m.any(): out.append(f"z{z0:.2f}: x {X[m,0].min():.4f}-{X[m,0].max():.4f} (-x gap {1000*(X[m,0].min()-lo):5.1f}, +x gap {1000*(hi-X[m,0].max()):5.1f})")
    print(f"pouch_{k+1}", "box", X.min(0).round(4), X.max(0).round(4)); [print("   ", o) for o in out]
