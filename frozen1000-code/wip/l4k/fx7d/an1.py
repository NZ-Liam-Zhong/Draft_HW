import numpy as np, json, sys
z = np.load(sys.argv[1]); r = json.load(open(sys.argv[2]))
names = r["variants"]
rest = z["ctrl_0"]  # ctrl wrote rest + offset; offsets differ per variant -> use extents only (translation-free)
def ext(P): return P.max(0) - P.min(0)
def rg(P): return np.sqrt(((P - P.mean(0))**2).sum(1).mean())
for nm in names:
    s0, s5 = z[f"{nm}_0"], z[f"{nm}_500"]
    conv = r["by_step"]["500"][nm]["edge_vs_rest_min_med_max"][1]
    print(f"{nm:12s} conv_med={conv:.4f} maxext={ext(s0).max()/ext(rest).max():.4f} "
          f"diag={np.linalg.norm(ext(s0))/np.linalg.norm(ext(rest)):.4f} rg={rg(s0)/rg(rest):.4f} "
          f"aabbvol^(1/3)={np.cbrt(np.prod(ext(s0))/np.prod(ext(rest))):.4f}")
