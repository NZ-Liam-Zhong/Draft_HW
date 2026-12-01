"""fixer1aa OPEN-SEAL wrap construction (numpy only; derived from fixer1w's wrap1uw.py): bag film wrapped as a tube round
a roller in a closed carton. All geometry in the ROLLER frame (x = roller axis, origin = roller collider centre, z = up).
Columns run seam (closed end, -x) -> mouth (+x). The seal is OPEN: the top strips (A layer) and the bottom strips (B layer)
are two separate chains past the +x end; each layer's chain folds about its OWN thin hinge (on its own film line at the
8 mm gap) and each layer has its own placement, so the two halves may separate (the mouth gathers into the carton end)."""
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
    # -- the seal, OPEN: per layer (A = top strips + the A film they hold, B = bottom strips + the B film they hold)
    #    start chain frame: strip-1 pair centre -> (x_pf + half_row, y_c, z1), then the layer's own offset d_A / d_B;
    #    groups 0 and 2 fold about the layer's own hinge line (parallel to the roller axis, at that layer's film line
    #    at the gap centre), angle per layer and group. Group 1 is the layer's reference (no fold).
    O1 = np.mean([groups[1]["bodies"][k][0] for k in groups[1]["bodies"]], 0)
    T = np.array([x_pf + 0.5 * P["pitch"], P["y_c"], P["z1"]]) - O1
    X = np.full((N, 3), np.nan)
    fixed = np.zeros(N, bool)
    body_out = {}
    OP = P["open"]
    zfilm = {"A": float(np.median(W0[groups[1]["A"], 2])), "B": float(np.median(W0[groups[1]["B"], 2]))}
    hinges = {0: P["v_hinge01"], 2: P["v_hinge12"]}
    xf = {}
    for lay, key_pref in (("A", "top"), ("B", "bottom")):
        Lp = OP[lay]
        D = T + np.array([Lp.get("dx", 0.0), Lp.get("dy", 0.0), Lp.get("dz", 0.0)])
        Hr = np.array([0.0, float(np.mean(W0[groups[1][lay], 1])), zfilm[lay]])  # the layer's group-1 centre line
        Rr = rot_x(Lp.get("roll", 0.0))  # the whole layer chain rolled about the roller axis (after its folds)
        sg = Lp.get("sign", 1.0)  # +1: arms up like B's U (0 by -ang, 2 by +ang); -1: mirrored
        for i, g in enumerate(groups):
            if i == 1:
                Ri, Hi = np.eye(3), Hr
            else:
                ang = Lp["fold0"] if i == 0 else Lp["fold2"]
                Ri = rot_x(sg * (-ang if i == 0 else ang))
                Hi = np.array([0.0, hinges[i] + Lp.get("hy%d" % i, 0.0), zfilm[lay] + Lp.get("hz", 0.0)])
            # x -> Rr (Ri (x - Hi) + Hi - Hr) + Hr + D
            xf[(lay, i)] = (Rr @ Ri, Hi, Rr @ (Hi - Hr) + Hr + D)
        for i, g in enumerate(groups):
            R_, H, O = xf[(lay, i)]
            idx = g[lay]
            X[idx] = (W0[idx] - H) @ R_.T + O
            fixed[idx] = True
            for k, (p, Rb) in g["bodies"].items():
                if k.startswith(key_pref):
                    body_out[k] = ((p - H) @ R_.T + O, R_ @ Rb)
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

    lw = np.asarray(P.get("loop_w") or [1.0] * (ncol - 1), float)
    lcum = np.r_[0.0, np.cumsum(lw)] / lw.sum() * Lh

    def loop(jf):  # fractional column -> (y, z>=0)
        s = float(np.interp(jf, np.arange(ncol), lcum))
        return np.array([np.interp(s, la, lp[:, 0]), np.interp(s, la, lp[:, 1])])
    rep["half_loop_m"] = round(Lh, 4)
    rep["loop_gap_max_mm"] = round(float(np.diff(lcum).max()) * 1000, 2)
    # -- C points (row 30 = u_strip_row) for every column and layer: from the fixed strip vertices; seam cols extend
    rowS = np.abs(u - P["u_strip_row"]) < 1e-4
    Cpt = {}
    for k in np.where(rowS & fixed)[0]:
        Cpt[(int(col[k]), int(side[k]))] = X[k]
    for jc, jn in ((0, 1), (ncol - 1, ncol - 2)):  # seam columns: 10 mm beyond the end strip column, along the chain
        mid_n = 0.5 * (Cpt[(jn, 1)] + Cpt[(jn, -1)])
        jn2 = jn + (1 if jc == 0 else -1)
        mid_n2 = 0.5 * (Cpt[(jn2, 1)] + Cpt[(jn2, -1)])
        ly0 = loop(jc)
        tgt = np.array([x_hi_face_placeholder, ly0[0], 0.0]) if False else np.array([mid_n[0], ly0[0], 0.0])
        d = tgt - mid_n
        d[0] = 0.0
        d /= np.linalg.norm(d)
        Cpt[(jc, 0)] = mid_n + P["pitch"] * P.get("seam_mouth_frac", 0.95) * d  # toward its own loop point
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
    # per layer-column ("cid" = (col, side)): +x leg (K2 -> T2 -> C) and -x corner (T1 -> K1) lengths
    Lpr = xe_r - xe_l
    avail = L_col - Lpr
    cids = [(j, 0) for j in (0, ncol - 1)] + [(j, sg) for j in range(1, ncol - 1) for sg in (1, -1)]
    ci = {c_: i for i, c_ in enumerate(cids)}
    LG = {c_: legs(*c_)[1] for c_ in cids}
    lr_c = {c_: plen(LG[c_][2:]) for c_ in cids}
    cl_c = {c_: plen(LG[c_][:2]) for c_ in cids}
    dx_c = {c_: float(LG[c_][0][0] - x_mf) for c_ in cids}
    S0s = {}
    for j in (0, ncol - 1):
        T1 = LG[(j, 0)][0]
        S0s[j] = np.array([x_mf, T1[1], P["z_seam_meet"]])
    # LP: choose the +x-leg rest allocation R per cid (rows on the prism sit at x = xe_r - (L_col - prog) + R), so
    # every inter-column edge stays <= rest on the prism, every leg gets >= its geometric length, the seam closes
    from scipy.optimize import linprog
    nv = len(cids) + 1
    A_ub, b_ub = [], []

    LPTAG = []

    def row(d, rhs, tag=""):
        LPTAG.append(tag)
        r_ = np.zeros(nv)
        for k_, v_ in d.items():
            r_[k_] += v_
        A_ub.append(r_)
        b_ub.append(rhs)
    T_ = nv - 1
    for c_ in cids:
        row({ci[c_]: -1.0, T_: 1.0}, -lr_c[c_], f'leg{c_}')  # R >= lr + t
    for j in (0, ncol - 1):
        c_ = (j, 0)
        need = float(np.linalg.norm(S0s[j] - LG[c_][0])) + cl_c[c_]
        row({ci[c_]: 1.0, T_: 1.0}, avail - need)
    Dj = {}
    for j in range(1, ncol - 1):
        ca, cb = (j, 1), (j, -1)
        pa, pb = LG[ca][0][1:], LG[cb][0][1:]
        Dj[j] = float(np.linalg.norm(pa - pb))
        row({ci[ca]: 1.0, ci[cb]: 1.0, T_: 1.0}, tag=f'seam{j}', rhs=2 * avail - cl_c[ca] - cl_c[cb] - Dj[j] - (dx_c[ca] ** 2 + dx_c[cb] ** 2) / 0.04 - P['seam_allow'])  # sqrt(d^2+dx^2) <= d + dx^2/(2*0.02) for d >= 20 mm
    loop2 = {c_: LG[c_][1][1:] for c_ in cids}  # K1's (y, z): the loop point
    cid_of = [None] * N
    for k in range(N):
        if fixed[k] or lip[k] or (side[k] == 0 and abs(prog[k]) < 1e-5):
            continue
        cid_of[k] = (int(col[k]), int(side[k]))
    E0 = edges_of(tri)
    ncon = 0
    seen = set()
    for e0, e1 in E0:
        c0_, c1_ = cid_of[e0], cid_of[e1]
        if c0_ is None or c1_ is None or c0_ == c1_:
            continue
        lre = float(np.linalg.norm(Rw[e0] - Rw[e1]))
        w12 = float(np.linalg.norm(loop2[c0_] - loop2[c1_]))
        s_ = math.sqrt(max(lre * lre - w12 * w12, 0.0)) * P["shear_frac"]
        dp = float(prog[e1] - prog[e0])
        key = (c0_, c1_, round(dp, 4))
        if key in seen:
            continue
        seen.add(key)
        # x1 - x0 = dp + R1 - R0 in [-s, s]
        row({ci[c1_]: 1.0, ci[c0_]: -1.0, T_: 1.0}, s_ - dp, f'sh+{c0_}{c1_}{dp*1000:.0f}')
        row({ci[c1_]: -1.0, ci[c0_]: 1.0, T_: 1.0}, s_ + dp, f'sh-{c0_}{c1_}{dp*1000:.0f}')
        ncon += 1
    cobj = np.zeros(nv)
    cobj[T_] = -1.0
    bnds = [(0, avail)] * len(cids) + [(-0.05, 0.05)]
    lp = linprog(cobj, A_ub=np.array(A_ub), b_ub=np.array(b_ub), bounds=bnds, method="highs")
    if lp.status != 0:
        raise RuntimeError(f"wrap: allocation LP failed: {lp.message}")
    Rc = {c_: float(lp.x[ci[c_]]) for c_ in cids}
    try:
        mg = np.asarray(lp.ineqlin.marginals)
        tags = rep.setdefault("_tags", None)
        rep["lp_binding"] = [(int(i), round(float(mg[i]), 3), LPTAG[i]) for i in np.argsort(mg)[:14] if mg[i] < -1e-6]
    except Exception as exc:  # noqa
        rep["lp_binding"] = str(exc)
    rep["alloc_lp_margin_mm"] = round(float(lp.x[T_]) * 1000, 2)
    rep["alloc_lp_edges"] = ncon
    rep["alloc_R_mm"] = {f"{j}{'S' if sg == 0 else 'AB'[sg < 0]}": round(Rc[(j, sg)] * 1000, 1) for (j, sg) in cids}
    for j in range(1, ncol - 1):
        ca, cb = (j, 1), (j, -1)
        bA = avail - Rc[ca] - cl_c[ca]
        bB = avail - Rc[cb] - cl_c[cb]
        pa = np.r_[x_mf, LG[ca][0][1:]]
        pb = np.r_[x_mf, LG[cb][0][1:]]
        dA = min(max(0.5 * (Dj[j] + bA - bB), 0.0), Dj[j])
        S0s[j] = pa + (pb - pa) * (dA / max(Dj[j], 1e-9))
    for k in range(N):
        if fixed[k] or lip[k]:
            continue
        j, sg = int(col[k]), int(side[k])
        if sg == 0 and abs(prog[k]) < 1e-5:
            X[k] = S0s[j]
            continue
        c_ = (j, sg)
        Q, R_ = LG[c_], Rc[c_]
        b = L_col - prog[k]
        if b < 0:
            X[k] = Q[-1] + np.array([-b, 0.0, 0.0])
        elif b <= R_:
            leg = np.array(Q[2:])[::-1]  # C -> T2 -> K2
            sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(leg, axis=0), axis=1))]
            g = b * sl[-1] / max(R_, 1e-9)
            X[k] = np.array([np.interp(g, sl, leg[:, d]) for d in range(3)])
        elif b <= R_ + Lpr:
            X[k] = Q[2] - np.array([b - R_, 0.0, 0.0])
        else:
            leg = np.array([Q[1], Q[0], S0s[j]])  # K1 -> T1 -> S0
            sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(leg, axis=0), axis=1))]
            g = (b - R_ - Lpr) * sl[-1] / max(avail - R_, 1e-9)
            X[k] = np.array([np.interp(g, sl, leg[:, d]) for d in range(3)])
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
    rep["_fixed"] = fixed
    return X, body_out, rep, E, lr


def obb_sep(p1, R1, h1, p2, R2, h2):
    """separating distance of two OBBs (SAT; <0: overlap depth lower bound)"""
    axes = [R1[:, i] for i in range(3)] + [R2[:, i] for i in range(3)]
    axes += [np.cross(R1[:, i], R2[:, j]) for i in range(3) for j in range(3)]
    best = -np.inf
    for ax in axes:
        n = np.linalg.norm(ax)
        if n < 1e-9:
            continue
        ax = ax / n
        r1 = sum(h1[i] * abs(R1[:, i] @ ax) for i in range(3))
        r2 = sum(h2[i] * abs(R2[:, i] @ ax) for i in range(3))
        best = max(best, abs((p2 - p1) @ ax) - r1 - r2)
    return best


def obb_sdist(X, p, R, h):
    L = (X - p) @ R
    dout = np.maximum(np.abs(L) - h, 0.0)
    o = np.linalg.norm(dout, axis=1)
    ins = (h - np.abs(L)).min(1)
    return np.where(o > 0, o, -np.maximum(ins, 0))


def kabsch(A, B):
    ca, cb = A.mean(0), B.mean(0)
    Hm = (A - ca).T @ (B - cb)
    U, _, Vt = np.linalg.svd(Hm)
    Dm = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ Dm @ U.T
    return R, cb - R @ ca


def open_checks(X, W0, groups, body_out, E, nA):
    """strip-strip separations (every pair), other-layer film vs each strip, and the level1 writer's own strip
    placement emulated (8 nearest START film points, Kabsch start -> goal) vs the intended pose."""
    rep = {}
    half, start = {}, {}
    for g in groups:
        half.update(g["half"])
        start.update(g["bodies"])
    ks = sorted(body_out)
    seps = {}
    for i_, a_ in enumerate(ks):
        for b_ in ks[i_ + 1:]:
            seps[f"{a_}|{b_}"] = round(obb_sep(*body_out[a_], half[a_], *body_out[b_], half[b_]) * 1000, 2)
    rep["strip_pair_sep_mm"] = seps
    rep["strip_pair_sep_min_mm"] = min(seps.values())
    M = 0.5 * (X[E[:, 0]] + X[E[:, 1]])
    isA_e = (E[:, 0] < nA) & (E[:, 1] < nA)
    isB_e = (E[:, 0] >= nA) & (E[:, 1] >= nA)
    fs = {}
    for k in ks:
        p, R = body_out[k]
        other = np.arange(len(X)) >= nA if k.startswith("top") else np.arange(len(X)) < nA
        oe = isB_e if k.startswith("top") else isA_e
        d = min(float(obb_sdist(X[other], p, R, half[k]).min()), float(obb_sdist(M[oe], p, R, half[k]).min()))
        fs[k] = round(d * 1000, 2)
    rep["other_layer_film_vs_strip_mm"] = fs
    kab = {}
    for k in ks:
        p0, R0 = start[k]
        idx = np.argsort(np.linalg.norm(W0 - p0, axis=1))[:8]
        R, t = kabsch(W0[idx], X[idx])
        pk, Rk = R @ p0 + t, R @ R0
        p1, R1 = body_out[k]
        s = np.array([[i, j, l] for i in (-1, 1) for j in (-1, 1) for l in (-1, 1)], float) * half[k]
        dmax = float(np.linalg.norm((pk + s @ Rk.T) - (p1 + s @ R1.T), axis=1).max())
        kab[k] = {"corner_err_mm": round(dmax * 1000, 2), "n_other_layer": int(((idx >= nA) if k.startswith("top") else (idx < nA)).sum())}
    rep["l1_writer_kabsch_vs_intended"] = kab
    rep["l1_writer_kabsch_err_max_mm"] = max(v["corner_err_mm"] for v in kab.values())
    return rep


def bridge_bound(X, Rw, E, fixed):
    """lower bound on the stretch any relaxation must leave: a free vertex between two fixed (strip-held) neighbours
    must span |Xa - Xb| with rest length l_a + l_b"""
    nb = {}
    for a, b in E:
        nb.setdefault(int(a), []).append(int(b)); nb.setdefault(int(b), []).append(int(a))
    worst, who = 0.0, None
    for v, ns in nb.items():
        if fixed[v]:
            continue
        fs = [n for n in ns if fixed[n]]
        for i in range(len(fs)):
            for j in range(i + 1, len(fs)):
                a, b = fs[i], fs[j]
                r = float(np.linalg.norm(X[a] - X[b]) / (np.linalg.norm(Rw[a] - Rw[v]) + np.linalg.norm(Rw[b] - Rw[v])))
                if r > worst:
                    worst, who = r, (a, v, b)
    # fixed-fixed edges too
    for a, b in E:
        if fixed[a] and fixed[b]:
            r = float(np.linalg.norm(X[a] - X[b]) / np.linalg.norm(Rw[a] - Rw[b]))
            if r > worst:
                worst, who = r, (int(a), int(b))
    return round(worst, 4), who
