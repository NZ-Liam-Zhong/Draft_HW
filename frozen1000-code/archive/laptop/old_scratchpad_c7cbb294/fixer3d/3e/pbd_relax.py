# pbd_relax.py CFG.json : relax each make_pillow2 bag goal into a low-strain resting shape round its case (fixer3e)
# The analytic pillow (make_pillow2) is only approximately length-preserving (per-axis map; up to +22..48 % edge stretch
# at the seams/corners), and a stretched film snaps the case out. This runs position-based relaxation on the goal mesh:
# edge lengths -> the bag's REST lengths (restShapePoints), weak bending (2-ring distances), the closed case box (+gaps)
# as an obstacle, the floor, bin bounds, top/bottom film non-crossing (min layer gap), and a small gravity so loose film
# lies down. Output overwrites <bag>_goal.npy (analytic copy kept as <bag>_goal_analytic.npy) + prints strain stats.
# relax.unilateral: edges resist stretch only (a thin film buckles freely), slack: target edge = rest*(1-slack)
# cfg extras: relax {iters, gravity, layer_gap, wall_gap, top_gap, bot_gap, bounds:[x0,x1,y0,y1]},
#             per bag case_box_w [dx0,dx1,dy0,dy1] (world-axis box round the case centre, incl. lid tab)
import json, sys, os, numpy as np
from pxr import Usd, UsdGeom
C = json.load(open(sys.argv[1])); st = Usd.Stage.Open(C["bundle"] + "/scene.usda"); out = C["out_dir"]
g = json.load(open(f"{out}/goal.json")); R = C.get("relax", {})
FL = C["floor"]; FF = C.get("film_floor", 0.0008); ZC = FL + C["bot_gap"] + FF; HC = C["case_h"]
IT = R.get("iters", 3000); IT2 = R.get("iters_nograv", 3000); OM = R.get("omega", 1.5); UNI = R.get("unilateral", False); SL = R.get("slack", 0.0); GR = R.get("gravity", 2e-5); LG = R.get("layer_gap", 0.0012)
WG = R.get("wall_gap", 0.0025); TG = R.get("top_gap", C["top_gap"]); BG = R.get("bot_gap", C["bot_gap"])
BND = R.get("bounds")
for bag, b in C["bags"].items():
    p = st.GetPrimAtPath(f"/root/Deformables/{bag}"); m = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)).T
    RS = np.array(p.GetAttribute("omniphysics:restShapePoints").Get()) @ m[:3, :3].T
    tri = np.array(p.GetAttribute("faceVertexIndices").Get()).reshape(-1, 3)
    E = np.unique(np.sort(np.r_[tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [0, 2]]], axis=1), axis=0)
    # bending: the two far vertices of each pair of triangles sharing an edge
    from collections import defaultdict
    ef = defaultdict(list)
    for t in tri:
        for i in range(3):
            a, c = sorted((t[i], t[(i + 1) % 3])); ef[(a, c)].append(t[(i + 2) % 3])
    Bd = np.array([sorted(v[:2]) for v in ef.values() if len(v) >= 2])
    L0 = np.linalg.norm(RS[E[:, 0]] - RS[E[:, 1]], axis=1); B0 = np.linalg.norm(RS[Bd[:, 0]] - RS[Bd[:, 1]], axis=1)
    src = f"{out}/{bag}_goal.npy"; ana = f"{out}/{bag}_goal_analytic.npy"
    if not os.path.exists(ana): np.save(ana, np.load(src))
    X = np.load(ana).copy(); n = C.get("n_top") or len(X) // 2
    top = np.arange(len(X)) < n
    adj = np.zeros((len(X), len(X)), bool); adj[E[:, 0], E[:, 1]] = adj[E[:, 1], E[:, 0]] = True
    adj |= np.eye(len(X), dtype=bool)
    pairmask = (top[:, None] != top[None, :]) & ~adj
    cx, cy = g["poses"][b["case"]][:2]; bx = b["case_box_w"]
    lo = np.array([cx + bx[0] - WG, cy + bx[2] - WG, ZC - BG]); hi = np.array([cx + bx[1] + WG, cy + bx[3] + WG, ZC + HC + TG])
    def cons(X, w):
        D = X[E[:, 1]] - X[E[:, 0]]; l = np.linalg.norm(D, axis=1) + 1e-12
        tgt = L0 * (1 - SL)
        dl = (l - tgt) if not UNI else np.maximum(l - tgt, 0.0)  # unilateral: a film only resists stretch
        corr = (D * (dl / l)[:, None]) * 0.5
        acc = np.zeros_like(X); cnt = np.zeros(len(X))
        np.add.at(acc, E[:, 0], corr); np.add.at(acc, E[:, 1], -corr); np.add.at(cnt, E[:, 0], 1); np.add.at(cnt, E[:, 1], 1)
        D = X[Bd[:, 1]] - X[Bd[:, 0]]; l = np.linalg.norm(D, axis=1) + 1e-12
        corr = (D * ((np.maximum(l - B0, 0.0) if UNI else (l - B0)) / l)[:, None]) * 0.5 * w
        np.add.at(acc, Bd[:, 0], corr); np.add.at(acc, Bd[:, 1], -corr); np.add.at(cnt, Bd[:, 0], w); np.add.at(cnt, Bd[:, 1], w)
        return X + OM * acc / np.maximum(cnt, 1)[:, None]
    for it in range(IT + IT2):
        if it < IT: X[:, 2] -= GR
        X = cons(X, 0.1)
        # layer non-crossing: top/bottom points closer than LG pushed apart
        if it % 5 == 0:
            Dm = X[:, None, :] - X[None, :, :]; dd = np.linalg.norm(Dm, axis=2)
            close = pairmask & (dd < LG)
            if close.any():
                i, j = np.nonzero(close); dv = Dm[i, j] / (dd[i, j][:, None] + 1e-12) * ((LG - dd[i, j]) * 0.5)[:, None]
                acc = np.zeros_like(X); np.add.at(acc, i, dv); X += acc
        # case box obstacle: inside points to the nearest face
        ins = np.all((X > lo) & (X < hi), axis=1)
        if ins.any():
            Y = X[ins]; dlo = Y - lo; dhi = hi - Y; dm = np.minimum(dlo, dhi); ax = np.argmin(dm, axis=1)
            for k in range(len(Y)):
                a = ax[k]; Y[k, a] = lo[a] if dlo[k, a] < dhi[k, a] else hi[a]
            X[ins] = Y
        X[:, 2] = np.maximum(X[:, 2], FL + FF)
        if BND:
            X[:, 0] = np.clip(X[:, 0], BND[0], BND[1]); X[:, 1] = np.clip(X[:, 1], BND[2], BND[3])
    s = np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1) / L0 - 1
    s0 = np.linalg.norm(np.load(ana)[E[:, 0]] - np.load(ana)[E[:, 1]], axis=1) / L0 - 1
    Dm = np.linalg.norm(X[:, None, :] - X[None, :, :], axis=2); dmin = Dm[pairmask].min()
    inside = int(np.all((X > lo + 1e-4) & (X < hi - 1e-4), axis=1).sum())
    ovtop = X[top & (abs(X[:, 0] - cx) < 0.01) & (abs(X[:, 1] - cy) < 0.01), 2]
    print(json.dumps({"bag": bag, "strain_before": [round(float(np.quantile(s0, q)), 3) for q in (0.05, 0.5, 0.95)] + [round(float(s0.max()), 3)],
                      "strain_after_p5_med_p95_max": [round(float(np.quantile(s, q)), 3) for q in (0.05, 0.5, 0.95)] + [round(float(s.max()), 3)],
                      "min_layer_dist_mm": round(float(dmin) * 1e3, 2), "pts_in_case_box": inside,
                      "top_over_case_z": [round(float(ovtop.min()), 4), round(float(ovtop.max()), 4)] if len(ovtop) else None,
                      "xyz_min": X.min(0).round(4).tolist(), "xyz_max": X.max(0).round(4).tolist(), "case_box_lo_hi": [lo.round(4).tolist(), hi.round(4).tolist()],
                      "worst_edges": [[int(E[i, 0]), int(E[i, 1]), round(float(s[i]), 3), np.round(X[E[i, 0]], 4).tolist()] for i in np.argsort(-s)[:4]]}))
    np.save(src, X)
