# fixer1ak: bag_pocket counts (film on both sides within lateral r) for an inner bag centroid along a GIVEN axis
import json, sys, os, numpy as np
g = json.load(open(sys.argv[1])); dp = g["deformable_points"]
def P(k):
    v = dp[k]
    if "points" in v: return np.asarray(v["points"], float).reshape(-1, 3)
    return np.load(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), v["file"])).astype(float).reshape(-1, 3)
B = P(sys.argv[2]); r = float(sys.argv[4])
for k in sys.argv[3].split(","):
    x = P(k).mean(0)
    for name, n in (("z", [0, 0, 1]), ("y", [0, 1, 0]), ("x", [1, 0, 0])):
        n = np.array(n, float); rel = B - x; al = rel @ n; lat = np.linalg.norm(rel - np.outer(al, n), axis=1); near = al[lat <= r]
        print(k, "axis", name, "pos", int((near > 0).sum()), "neg", int((near < 0).sum()))
