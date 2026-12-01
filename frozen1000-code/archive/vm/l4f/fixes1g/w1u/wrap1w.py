"""fixer1w wrap construction (numpy only): bag film wrapped as a tube round a roller in a closed carton.
All geometry in the ROLLER frame (x = roller axis, origin = roller collider centre, z = up).
Columns run seam (closed end, -x) -> mouth (+x); the closed seal (3 rigid pairs) is a U collar past the +x end."""
import math
import numpy as np


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def edges_of(tri):
    E = np.sort(np.r_[tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]], 1)
    return np.unique(E, axis=0)


def box_push(X, boxes, infl):
    """push points out of axis-aligned boxes (lo, hi) inflated by infl; returns moved X and count"""
    n = 0
    for lo, hi in boxes:
        l, h = lo - infl, hi + infl
        ins = np.all((X > l) & (X < h), 1)
        if not ins.any():
            continue
        Y = X[ins]
        d = np.stack([Y - l, h - Y], 2)  # (m,3,2) distances to each face
        k = d.reshape(len(Y), 6).argmin(1)
        ax, sd = k // 2, k % 2
        Y[np.arange(len(Y)), ax] = np.where(sd == 0, l[ax], h[ax])
        X[ins] = Y
        n += int(ins.sum())
    return X, n


def box_sdist(X, boxes):
    """signed distance of points to the union of boxes (negative inside)"""
    best = np.full(len(X), np.inf)
    for lo, hi in boxes:
        dout = np.maximum(np.maximum(lo - X, X - hi), 0.0)
        o = np.linalg.norm(dout, axis=1)
        ins = np.minimum(X - lo, hi - X).min(1)
        sd = np.where(o > 0, o, -np.maximum(ins, 0))
        best = np.minimum(best, sd)
    return best


def build(Rw, W0, tri, groups, boxes, in_lo, in_hi, P):
    """Rw rest (flat, bag frame = world start axes), W0 start points (world), tri, groups: list of 3 dicts
    {"A": idx top-layer attached, "B": idx bottom-layer attached, "bodies": {name: (p, R)} start strip poses world,
    "t_inner": inner face offset above the outer face (m)}; boxes: roller collider AABBs in roller frame [(lo,hi)];
    in_lo/in_hi: carton interior in roller frame. P: params dict. Returns (X target in roller frame, strip body
    poses in roller frame, report)."""
    N = len(Rw)
    u, v, zr = Rw[:, 0], Rw[:, 1], Rw[:, 2]
    isA = np.arange(N) < P["nA"]
    zA = np.round(zr, 4)
    seam = isA & (np.abs(zA - P["z_seam"]) < 2e-4)
    lip = (~isA) & (u > P["u_mouth"] + 1e-4)
    col = np.round((v - P["v0"]) / P["pitch"]).astype(int)
    ncol = int(col.max()) + 1
    side = np.where(seam, 0, np.where(isA, 1, -1))
    prog = u - P["u_seam"]  # rest arc length from the seam row along a column
    L_col = P["u_strip_row"] - P["u_seam"]  # 0.300
    rim = P["rim_half"]
    c = P["clear"]
    a = rim + c
    X_l, X_r = P["x_lo"], P["x_hi"]  # roller ends (end-disc faces) in roller frame
    x_mf, x_pf = X_l - c, X_r + c
    # -- the seal: rigid groups. start chain frame: strip-1 pair centre -> (x_pf + half_row, y_c, z1)
    O1 = np.mean([groups[1]["bodies"][k][0] for k in groups[1]["bodies"]], 0)
    T = np.array([x_pf + 0.5 * P["pitch"], P["y_c"], P["z1"]]) - O1  # translation (start axes == roller axes)
    X = np.full((N, 3), np.nan)
    fixed = np.zeros(N, bool)
    body_out = {}
    zB = min(float(W0[g["B"], 2].min()) for g in groups)
    # outer face of the bottom strips (the hinge surface): bottom strip centre z - half thickness
    z_out = min(float(groups[i]["bodies"][k][0][2]) for i in range(3) for k in groups[i]["bodies"] if "bottom" in k) - P["strip_half_t"]
    hinges = {0: P["v_hinge01"], 2: P["v_hinge12"]}
    folds = {0: -P["fold0"], 2: P["fold2"]}
    Gs = []
    for i, g in enumerate(groups):
        if i == 1:
            R_, H = np.eye(3), np.zeros(3)
        else:
            R_ = rot_x(folds[i])
            H = np.array([0.0, hinges[i], z_out - P["hinge_out"]])
        Gs.append((R_, H))
        idx = np.r_[g["A"], g["B"]]
        X[idx] = (W0[idx] - H) @ R_.T + H + T
        fixed[idx] = True
        for k, (p, Rb) in g["bodies"].items():
            body_out[k] = ((p - H) @ R_.T + H + T, R_ @ Rb)
    # strip boxes must not intersect each other (pairs of different groups)
    def corners(p, Rb, half):
        s = np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], float)
        return p + (s * half) @ Rb.T
    rep = {}
    # -- loop (upper half for A, mirrored for B): inflated rim square, param by arc length from (-a,0) over the top
    seg = [(np.array([-a, 0.0]), np.array([-a, rim])), "arcL", (np.array([-rim, a]), np.array([rim, a])), "arcR",
           (np.array([a, rim]), np.array([a, 0.0]))]
    pts = [np.array([-a, z]) for z in np.linspace(0, rim, 60)]
    pts += [np.array([-rim - c * math.cos(t), rim + c * math.sin(t)]) for t in np.linspace(0, math.pi / 2, 20)[1:]]
    pts += [np.array([y, a]) for y in np.linspace(-rim, rim, 120)[1:]]
    pts += [np.array([rim + c * math.sin(t), rim + c * math.cos(t)]) for t in np.linspace(0, math.pi / 2, 20)[1:]]
    pts += [np.array([a, z]) for z in np.linspace(rim, 0, 60)[1:]]
    lp = np.array(pts)
    la = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lp, axis=0), axis=1))]
    Lh = la[-1]

    def loop(jf):  # fractional column -> (y, z>=0)
        s = Lh * jf / (ncol - 1)
        return np.array([np.interp(s, la, lp[:, 0]), np.interp(s, la, lp[:, 1])])
    rep["half_loop_m"] = round(Lh, 4)
    # -- C points (row 30 = u_strip_row) for every column and layer: from the fixed strip vertices; seam cols extend
    rowS = np.abs(u - P["u_strip_row"]) < 1e-4
    Cpt = {}
    for k in np.where(rowS & fixed)[0]:
        Cpt[(int(col[k]), int(side[k]))] = X[k]
    for jc, jn in ((0, 1), (ncol - 1, ncol - 2)):  # seam columns: 10 mm beyond the end strip column, along the chain
        mid_n = 0.5 * (Cpt[(jn, 1)] + Cpt[(jn, -1)])
        jn2 = jn + (1 if jc == 0 else -1)
        mid_n2 = 0.5 * (Cpt[(jn2, 1)] + Cpt[(jn2, -1)])
        d = mid_n - mid_n2
        d /= np.linalg.norm(d)
        Cpt[(jc, 0)] = mid_n + P["pitch"] * d
    # -- column paths: S0 (seam point, -x face) -> T1 (round the -x rim edge) -> K1 -> K2 (prism over the rims)
    #    -> T2 (round the +x rim edge) -> C (the strip row). S0 per column balances the A and B budgets.
    xe_l, xe_r = X_l + P["rim_in"], X_r - P["rim_in"]  # rim box faces (end discs are smaller)
    s45 = math.sqrt(0.5)

    def legs(j, sg):
        ly = loop(j)
        if sg == 0:
            ly = np.array([ly[0], 0.0])
        L = np.array([ly[0], (1 if sg >= 0 else -1) * ly[1]])
        Bx = np.clip(L, -rim, rim)
        nn = L - Bx
        nn = nn / (np.linalg.norm(nn) + 1e-12)
        cc = c + P["corner_extra"]
        T1 = np.r_[xe_l - cc * s45, Bx + cc * s45 * nn]
        K1 = np.r_[xe_l, Bx + cc * nn]
        K2 = np.r_[xe_r, Bx + cc * nn]
        T2 = np.r_[xe_r + cc * s45, Bx + cc * s45 * nn]
        C3 = Cpt.get((j, sg))
        if C3 is None:
            C3 = Cpt[(j, 0)]
        return T1, [T1, K1, K2, T2, C3]

    def plen(Q):
        return float(np.linalg.norm(np.diff(np.array(Q), axis=0), axis=1).sum())
    S0s, bal = {}, {}
    for j in range(ncol):
        if j in (0, ncol - 1):
            T1, Q = legs(j, 0)
            S0s[j] = np.array([x_mf, T1[1], P["z_seam_meet"]])
            continue
        T1a, Qa = legs(j, 1)
        T1b, Qb = legs(j, -1)
        bA, bB = L_col - plen(Qa) - P["budget_margin"], L_col - plen(Qb) - P["budget_margin"]
        pa, pb = np.array([x_mf, T1a[1], T1a[2]]), np.array([x_mf, T1b[1], T1b[2]])
        D = float(np.linalg.norm(pa - pb))
        dA = min(max(0.5 * (D + bA - bB), 0.0), D)
        S0s[j] = pa + (pb - pa) * (dA / max(D, 1e-9))
        S0s[j][0] = x_mf
        bal[j] = [round(bA * 1000, 1), round(bB * 1000, 1), round(D * 1000, 1)]
    rep["seam_budget_mm_A_B_D"] = bal
    lg = {}
    for j in range(ncol):
        for sg in ((0,) if j in (0, ncol - 1) else (1, -1)):
            _, Q = legs(j, sg)
            lr_ = plen(Q[2:])
            ll_ = float(np.linalg.norm(S0s[j] - Q[0])) + plen(Q[:2])
            lg[f"{j}{'AB'[sg < 0] if sg else 'S'}"] = [round(ll_ * 1000, 1), round(lr_ * 1000, 1), round((L_col - plen(Q[1:3])) * 1000, 1)]
    rep["legs_mm_l_r_avail"] = lg
    rep["seam_infeasible_cols"] = [j for j, (x1, x2, x3) in bal.items() if x1 + x2 < x3 + 1.0]
    lens = {}
    for k in range(N):
        if fixed[k] or lip[k]:
            continue
        j, sg = int(col[k]), int(side[k])
        if sg == 0 and abs(prog[k]) < 1e-5:
            X[k] = S0s[j]
            continue
        _, Q = legs(j, sg)
        path = np.array([S0s[j]] + Q)
        sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        Lp = sl[-1]
        lens[(j, sg)] = Lp
        f = min(1.0, Lp / L_col)
        back = (L_col - prog[k]) * f
        if back < 0:  # past the strip row (the seam columns' mouth vertex): straight on along +x
            X[k] = path[-1] + np.array([-back / max(f, 1e-9), 0.0, 0.0])
            continue
        s_at = Lp - back
        X[k] = np.array([np.interp(s_at, sl, path[:, d]) for d in range(3)])
    rep["col_path_len_max_m"] = round(max(lens.values()), 4)
    # lip: folded into the plane past the strips, pointing into the U (toward the A side), from its mouth vertex
    mouth_row = np.abs(u - P["u_mouth"]) < 1e-4
    cen = np.nanmean(X[fixed], 0)
    for k in np.where(lip)[0]:
        j = int(col[k])
        m = [q for q in np.where(mouth_row & (col == j) & (~isA))[0]]
        if not m:
            m = [q for q in np.where(mouth_row & (col == j))[0]]
        base = X[m[0]]
        dl = u[k] - P["u_mouth"]
        inward = cen - base
        inward[0] = 0
        inward /= (np.linalg.norm(inward) + 1e-12)
        X[k] = base + np.array([P["lip_dx"], 0, 0]) + inward * math.sqrt(max(dl * dl - P["lip_dx"] ** 2, 0)) * 0.95
    assert np.isfinite(X).all(), np.where(~np.isfinite(X).all(1))[0][:10]
    # -- relaxation: edges <= rest, out of inflated roller boxes, inside the carton, fixed seal vertices
    E = edges_of(tri)
    lr = np.linalg.norm(Rw[E[:, 0]] - Rw[E[:, 1]], axis=1)
    lo_in, hi_in = in_lo + P["wall_gap"], in_hi - P["wall_gap"]
    infl = P["clear"] + P["relax_extra"]
    X0 = X.copy()
    w = (~fixed).astype(float)
    for it in range(P["iters"]):
        dv = X[E[:, 1]] - X[E[:, 0]]
        ln = np.linalg.norm(dv, axis=1) + 1e-12
        over = ln > lr * P["target_ratio"]
        corr = np.where(over, (ln - lr * P["target_ratio"]) / ln, 0.0)[:, None] * dv
        w0, w1 = w[E[:, 0]], w[E[:, 1]]
        ws = w0 + w1 + 1e-12
        acc = np.zeros_like(X)
        cnt = np.zeros(N)
        np.add.at(acc, E[:, 0], corr * (w0 / ws)[:, None])
        np.add.at(acc, E[:, 1], -corr * (w1 / ws)[:, None])
        np.add.at(cnt, E[:, 0], over)
        np.add.at(cnt, E[:, 1], over)
        X = X + P["omega"] * acc / np.maximum(cnt, 1)[:, None]
        # midpoints out of the boxes: push the two ends
        M = 0.5 * (X[E[:, 0]] + X[E[:, 1]])
        M2, nm = box_push(M.copy(), boxes, infl)
        if nm:
            dm = M2 - M
            mv = np.abs(dm).sum(1) > 0
            acc2 = np.zeros_like(X)
            np.add.at(acc2, E[mv, 0], dm[mv])
            np.add.at(acc2, E[mv, 1], dm[mv])
            c2 = np.zeros(N)
            np.add.at(c2, E[mv, 0], 1)
            np.add.at(c2, E[mv, 1], 1)
            X = X + acc2 / np.maximum(c2, 1)[:, None] * (c2 > 0)[:, None]
        X, _ = box_push(X, boxes, infl)
        X = np.clip(X, lo_in, hi_in)
        X[fixed] = X0[fixed]
    ln = np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1)
    st = ln / lr
    M = 0.5 * (X[E[:, 0]] + X[E[:, 1]])
    rep.update(edge_ratio_max=round(float(st.max()), 5), edge_ratio_min=round(float(st.min()), 5),
               edge_ratio_p95=round(float(np.percentile(st, 95)), 5), n_edges_over=int((st > 1.0 + 1e-6).sum()),
               worst_edges=[[int(E[i, 0]), int(E[i, 1]), round(float(st[i]), 4)] for i in np.argsort(-st)[:6]],
               clear_pts_min_m=round(float(box_sdist(X, boxes).min()), 5),
               clear_mid_min_m=round(float(box_sdist(M, boxes).min()), 5),
               carton_gap_min_m=round(float(min((X - in_lo).min(), (in_hi - X).min())), 5))
    # strip boxes pairwise (different groups) and vs roller boxes
    half = {k: groups[i]["half"][k] for i in range(3) for k in groups[i]["half"]}
    cs = {k: corners(p, R, half[k]) for k, (p, R) in body_out.items()}
    rep["strip_vs_roller_min_m"] = round(float(min(box_sdist(cc, boxes).min() for cc in cs.values())), 5)
    rep["strip_vs_carton_min_m"] = round(float(min(min((cc - in_lo).min(), (in_hi - cc).min()) for cc in cs.values())), 5)
    return X, body_out, rep, E, lr
