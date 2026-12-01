"""comp_overlap.py STAGED CONTAINER PART [--floor-tol F] : fixer2m (ruling 3). Body-frame compartment boxes of a container whose mesh is
yawed in its body frame overlap neighbouring compartments at the corners. Feasible origin set of compartment k = its floor cells eroded by
the part's min half-extent (hmin). For each k: cells of other compartments' feasible sets inside box_k (AABB(k) shrunk by hmin, the
comp_ord_prose box), then the least per-side shrink (2 mm steps) that excludes them all, keeping most of k's own feasible cells.
Prints JSON {k: {box, intruders, shrink, box_new, own_kept}}."""
import sys, json, itertools, numpy as np
S, CONT, PART = sys.argv[1], sys.argv[2], sys.argv[3]
src = open(__import__("os").path.expanduser("~/rss/fixes2/f2k/comp_ord_prose.py")).read().split("def cam_right")[0]
argv0 = sys.argv; sys.argv = [argv0[0], S] + (["--floor-tol", argv0[argv0.index("--floor-tol") + 1]] if "--floor-tol" in argv0 else []); exec(src); sys.argv = argv0
T = col_tris(body[CONT]); lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
xs = np.arange(lo[0], hi[0], 0.002); ys = np.arange(lo[1], hi[1], 0.002)
H = np.array([[top_hit(T, x, y) for y in ys] for x in xs]); floor = np.nanpercentile(H, 5); mask = (H < floor + FTOL) & np.isfinite(H)
lab, n = ndimage.label(ndimage.binary_erosion(mask, iterations=1))
Tt = col_tris(body[PART]).reshape(-1, 3); Mb = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(body[PART])))
Tt = Tt @ Mb[:3, :3] @ np.linalg.inv(Mb[:3, :3] / np.linalg.norm(Mb[:3, :3], axis=1, keepdims=True)); cen = Tt.mean(0)
ev, V = np.linalg.eigh(np.cov((Tt - cen).T)); Pj = (Tt - cen) @ V; hmin = float(min((Pj.max(0) - Pj.min(0)) / 2))
ker = int(round(hmin / 0.002)); comps = []
for i in range(1, n + 1):
    reg = lab == i
    if reg.sum() * 4e-6 < 4e-4: continue
    ii, jj = np.where(reg); box = [xs[ii.min()] - 0.002 + hmin, ys[jj.min()] - 0.002 + hmin, xs[ii.max()] + 0.002 - hmin, ys[jj.max()] + 0.002 - hmin]
    fe = ndimage.binary_erosion(reg, iterations=ker); fi, fj = np.where(fe)
    comps.append({"box": box, "feas": np.c_[xs[fi], ys[fj]]})
out = {"hmin": round(hmin, 4), "floor": round(float(floor), 4)}
steps = np.arange(0, 0.0401, 0.002)
for k, c in enumerate(comps):
    b = c["box"]; others = np.vstack([q["feas"] for j, q in enumerate(comps) if j != k and len(q["feas"])])
    inside = lambda P, bb: (P[:, 0] >= bb[0]) & (P[:, 0] <= bb[2]) & (P[:, 1] >= bb[1]) & (P[:, 1] <= bb[3])
    intr = others[inside(others, b)]; own = c["feas"]; best = None
    if len(intr):
        for s in itertools.product(steps, repeat=4):
            bb = [b[0] + s[0], b[1] + s[1], b[2] - s[2], b[3] - s[3]]
            if inside(intr, bb).any(): continue
            kept = int(inside(own, bb).sum())
            if best is None or kept > best[0] or (kept == best[0] and sum(s) < sum(best[1])): best = (kept, s, bb)
    else: best = (int(inside(own, b).sum()), (0, 0, 0, 0), b)
    out[k + 1] = {"box": [round(v, 4) for v in b], "intruder_cells": int(len(intr)), "own_feasible_cells": int(len(own)),
                  "shrink_x0y0x1y1": [round(float(v), 3) for v in best[1]], "box_new": [round(float(v), 4) for v in best[2]], "own_kept": best[0],
                  "centre": [round(float(v), 4) for v in own.mean(0)] if len(own) else None}
print(json.dumps(out))
