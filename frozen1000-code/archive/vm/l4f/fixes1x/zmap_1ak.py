# fixer1ak: max-z map (mm above table .75) of a goal deformable's points on a 2 cm xy grid, with inner-bag footprints marked
import json, sys, os, numpy as np
g = json.load(open(sys.argv[1])); dp = g["deformable_points"]
def P(k):
    v = dp[k]
    if "points" in v: return np.asarray(v["points"], float).reshape(-1, 3)
    return np.load(os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), v["file"])).astype(float).reshape(-1, 3)
B = P(sys.argv[2]); inn = [P(k) for k in sys.argv[3].split(",")] if len(sys.argv) > 3 else []
lo, hi = B.min(0), B.max(0); s = .02
xs = np.arange(lo[0], hi[0] + s, s); ys = np.arange(lo[1], hi[1] + s, s)
print("rows = x from", round(lo[0], 3), "step 20mm; cols = y from", round(lo[1], 3))
for x in xs:
    row = []
    for y in ys:
        m = (B[:, 0] >= x) & (B[:, 0] < x + s) & (B[:, 1] >= y) & (B[:, 1] < y + s)
        mark = " "
        for j, X in enumerate(inn):
            c = X.mean(0)
            if x <= c[0] < x + s and y <= c[1] < y + s: mark = "*"
        row.append((f"{(B[m, 2].max() - .75) * 1000:3.0f}" if m.any() else "  .") + mark)
    print(" ".join(row))
