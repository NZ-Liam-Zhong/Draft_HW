"""fixer1ai prototype: near-isometric 180-degree fold of a volumetric (TetMesh) slab about a width-axis hinge.
Rest R (n,3), tets T (m,4). Rest frame: length along x, width y, thickness z (bottom at z min).
A = x >= a_lim kept, B = x <= b_lim mirrored over (rigid: x' = 2*xm - x, z' = 2*zc - z), hinge nodes in between free;
free nodes minimise sum V0 * (|E|^2 + k*(log J)^2) (Green strain E, J = det F), J>0 barrier.
"""
import numpy as np
WEIGHT='vol'
DOWN=False
FIXY=False
POW=1
from scipy.optimize import minimize


def tet_DmInv(R, T):
    Dm = np.stack([R[T[:, 1]] - R[T[:, 0]], R[T[:, 2]] - R[T[:, 0]], R[T[:, 3]] - R[T[:, 0]]], 2)  # (m,3,3) columns
    V0 = np.linalg.det(Dm) / 6.0
    return np.linalg.inv(Dm), V0


def energy_grad(X, T, DmI, V0, k=2.0, j0=0.3, kb=1e3):
    Ds = np.stack([X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]], X[T[:, 3]] - X[T[:, 0]]], 2)
    F = Ds @ DmI
    f0, f1, f2 = F[:, :, 0], F[:, :, 1], F[:, :, 2]
    cof = np.stack([np.cross(f1, f2), np.cross(f2, f0), np.cross(f0, f1)], 2)  # dJ/dF
    J = (f0 * cof[:, :, 0]).sum(1)
    C = np.transpose(F, (0, 2, 1)) @ F
    E = 0.5 * (C - np.eye(3))
    Jc = np.maximum(J, j0)
    lJ = np.log(Jc)
    lo = J < j0
    w = np.abs(V0) / np.abs(V0).mean() if WEIGHT == 'vol' else np.ones(len(V0))
    psi = (E ** 2).sum((1, 2)) + k * lJ ** 2 + kb * np.where(lo, (j0 - J) ** 2, 0.0)
    dpsi_dJ = np.where(lo, -2 * kb * (j0 - J), 2 * k * lJ / Jc)
    P = 2.0 * F @ E + dpsi_dJ[:, None, None] * cof
    if POW != 1:
        e = float((w * psi ** POW).sum())
        P = (POW * psi ** (POW - 1))[:, None, None] * P
    else:
        e = float((w * psi).sum())
    H = w[:, None, None] * P @ np.transpose(DmI, (0, 2, 1))
    G = np.zeros_like(X)
    for c in range(3):
        np.add.at(G, T[:, c + 1], H[:, :, c])
        np.add.at(G, T[:, 0], -H[:, :, c])
    return e, G


def fold(R, T, a_lim, b_lim, xm, zc, free_extra=None, k=2.0, iters=3000):
    DmI, V0 = tet_DmInv(R, T)
    X = R.copy()
    B = R[:, 0] <= b_lim
    A = R[:, 0] >= a_lim
    X[B, 0] = 2 * xm - R[B, 0]
    X[B, 2] = 2 * zc - R[B, 2]
    free = ~(A | B)
    # B mirrored: orientation flips (det -1) unless mirrored twice: x and z both mirrored = rotation 180 deg about y. ok.
    # initial guess for free nodes: a semicircle sweep (neutral line) from A's edge to B's edge
    xs = R[free, 0]
    s = (xs - b_lim) / (a_lim - b_lim)  # 0 at B edge, 1 at A edge
    th = np.pi * (1 - s)  # angle swept from A
    zmid = 0.5 * (R[:, 2].min() + R[:, 2].max())
    rad = zc - zmid
    off = R[free, 2] - zmid
    cx = xm - 0.5 * (a_lim - b_lim) * 0  # hinge centre x
    hx = 0.5 * (a_lim + b_lim) - (0.5 * (a_lim + b_lim) - xm)
    X[free, 0] = (a_lim + 2 * xm - b_lim) / 2 * 0 + xm - (rad - off) * np.sin(th) * 0  # placeholder (overwritten below)
    # straight-line interpolation between the A edge column and the B image column (per y, z level)
    X[free, 0] = (1 - s) * (2 * xm - b_lim) + s * a_lim - 0.6 * rad * np.sin(np.pi * s)
    X[free, 2] = (1 - s) * (2 * zc - R[free, 2]) + s * R[free, 2]
    idx = np.where(free)[0]

    def fg(v):
        Y = X.copy()
        Y[idx] = v.reshape(-1, 3)
        e, G = energy_grad(Y, T, DmI, V0, k)
        if G is None:
            return 1e30, np.zeros(len(v))
        return e, G[idx].ravel()

    e0, _ = fg(X[idx].ravel())
    if not np.isfinite(e0) or e0 >= 1e29:
        # untangle: relax free nodes with a pure edge-spring pass first
        pass
    r = minimize(fg, X[idx].ravel(), jac=True, method="L-BFGS-B", options={"maxiter": iters, "maxcor": 30, "gtol": 1e-9, "ftol": 1e-12})
    X[idx] = r.x.reshape(-1, 3)
    return X, r, free


def report(R, T, X, tri=None):
    DmI, V0 = tet_DmInv(R, T)
    Ds = np.stack([X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]], X[T[:, 3]] - X[T[:, 0]]], 2)
    J = np.linalg.det(Ds @ DmI)
    Ed = np.unique(np.sort(np.concatenate([T[:, [i, j]] for i in range(4) for j in range(i + 1, 4)]), 1), axis=0)
    l0 = np.linalg.norm(R[Ed[:, 0]] - R[Ed[:, 1]], axis=1)
    l1 = np.linalg.norm(X[Ed[:, 0]] - X[Ed[:, 1]], axis=1)
    er = l1 / l0
    vol0 = np.abs(V0).sum()
    vol1 = (np.linalg.det(Ds) / 6.0).sum() * np.sign(V0[0])
    return {"edge_ratio_min": float(er.min()), "edge_ratio_max": float(er.max()),
            "edge_ratio_p1_p99": [float(np.percentile(er, 1)), float(np.percentile(er, 99))],
            "edges_out_15pct": int((np.abs(er - 1) > 0.15).sum()), "n_edges": len(er),
            "tet_J_min": float(J.min()), "tet_J_max": float(J.max()), "tets_J_out_0.8_1.25": int(((J < 0.8) | (J > 1.25)).sum()),
            "volume_ratio": float(vol1 / vol0)}


def inside_other_tets(X, T, eps=1e-7):
    """vertices strictly inside a tet they don't belong to"""
    bad = []
    D = np.stack([X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]], X[T[:, 3]] - X[T[:, 0]]], 2)
    Di = np.linalg.inv(D)
    for v in range(len(X)):
        b = np.einsum("mij,mj->mi", Di, X[v] - X[T[:, 0]])
        l = np.c_[1 - b.sum(1), b]
        ins = (l > eps).all(1) & ~(T == v).any(1)
        if ins.any():
            bad.append((v, int(np.where(ins)[0][0])))
    return bad


def fold_cont(R, T, a_lim, b_lim, xm, zc, k=2.0, steps=36, iters=400, sign=None):
    """continuation: B rotated rigidly about the pivot (xm, zc) (y axis) by theta 0 -> pi in steps, free nodes
    re-minimised each step from the previous (valid) shape; at pi it is the mirror x' = 2xm - x, z' = 2zc - z"""
    DmI, V0 = tet_DmInv(R, T)
    B = R[:, 0] <= b_lim
    A = R[:, 0] >= a_lim
    free = ~(A | B)
    idx = np.where(free)[0]
    X = R.copy()
    if sign is None:  # B's far end must go UP (over the A face at z max) -> sign so that z of B's end increases at small theta
        sign = 1.0
        tip = R[B][np.argmin(R[B, 0])]
        th = 0.1
        zz = zc + (tip[0] - xm) * (-np.sin(sign * th)) + (tip[2] - zc) * np.cos(sign * th)
        if zz < tip[2]:
            sign = -1.0
        if DOWN:
            sign = -sign
    hist = []
    for st in range(1, steps + 1):
        th = sign * np.pi * st / steps
        c, s_ = np.cos(th), np.sin(th)
        dx, dz = R[B, 0] - xm, R[B, 2] - zc
        Xn = X.copy()
        Xn[B, 0] = xm + c * dx + s_ * dz
        Xn[B, 2] = zc - s_ * dx + c * dz
        # free nodes: carry along by a blend so the first evaluation is valid more often
        def fg(v, Xb=Xn):
            Y = Xb.copy()
            Y[idx] = v.reshape(-1, 3)
            e, G = energy_grad(Y, T, DmI, V0, k)
            if G is None:
                return 1e30, np.zeros(len(v))
            if FIXY:
                G[:, 1] = 0.0
            return e, G[idx].ravel()
        # warm start: free nodes rotated by a fraction depending on x between b_lim (full) and a_lim (none)
        w = np.clip((a_lim - R[idx, 0]) / (a_lim - b_lim), 0, 1)
        best = None
        for frac in (None, 1.0):
            v0 = X[idx].copy()
            if frac is not None:
                tw = th * w
                cx, sx = np.cos(tw), np.sin(tw)
                ddx, ddz = X[idx, 0] - xm, X[idx, 2] - zc
                v0[:, 0] = xm + cx * ddx + sx * ddz
                v0[:, 2] = zc - sx * ddx + cx * ddz
            e0, _ = fg(v0.ravel())
            if e0 < 1e29 and (best is None or e0 < best[0]):
                best = (e0, v0)
        if best is None:
            return X, {"failed_at_step": st, "theta": float(th)}, free
        r = minimize(fg, best[1].ravel(), jac=True, method="L-BFGS-B", options={"maxiter": iters, "maxcor": 30, "gtol": 1e-9, "ftol": 1e-12})
        Xn[idx] = r.x.reshape(-1, 3)
        X = Xn
        hist.append(float(r.fun))
    r = minimize(fg, X[idx].ravel(), jac=True, method="L-BFGS-B", options={"maxiter": 5000, "maxcor": 30, "gtol": 1e-9, "ftol": 1e-12})
    X[idx] = r.x.reshape(-1, 3)
    return X, {"E": float(r.fun), "hist_last": hist[-3:]}, free


def surface_self_intersections(X, T, eps=1e-9):
    """boundary triangles of the tet mesh; count (segment = boundary edge, triangle) crossings between elements that
    share no vertex (a fold whose layers pass through each other)"""
    faces = np.concatenate([T[:, [0, 1, 2]], T[:, [0, 1, 3]], T[:, [0, 2, 3]], T[:, [1, 2, 3]]])
    fs = np.sort(faces, 1)
    u, c = np.unique(fs, axis=0, return_counts=True)
    F = u[c == 1]
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [0, 2]]]), 1), axis=0)
    P0, P1 = X[E[:, 0]], X[E[:, 1]]
    A, B, C = X[F[:, 0]], X[F[:, 1]], X[F[:, 2]]
    hits = 0
    for i in range(len(F)):
        share = (E[:, :, None] == F[i][None, None, :]).any((1, 2))
        e1, e2 = B[i] - A[i], C[i] - A[i]
        d = P1 - P0
        h = np.cross(d, e2)
        a = h @ e1
        ok = np.abs(a) > eps
        f = np.where(ok, 1.0 / np.where(ok, a, 1), 0)
        s = P0 - A[i]
        uu = f * (s * h).sum(1)
        q = np.cross(s, e1)
        vv = f * (d * q).sum(1)
        t = f * (e2 @ q.T) if False else f * (q @ e2)
        m = ok & ~share & (uu > 1e-6) & (vv > 1e-6) & (uu + vv < 1 - 1e-6) & (t > 1e-6) & (t < 1 - 1e-6)
        hits += int(m.sum())
    return hits, len(F), len(E)


def min_gap_nonadjacent(X, R, T, ring=0.02):
    """min distance between boundary vertices that are > ring apart along the rest shape (the folded layers' clearance)"""
    faces = np.concatenate([T[:, [0, 1, 2]], T[:, [0, 1, 3]], T[:, [0, 2, 3]], T[:, [1, 2, 3]]])
    u, c = np.unique(np.sort(faces, 1), axis=0, return_counts=True)
    bv = np.unique(u[c == 1])
    Xb, Rb = X[bv], R[bv]
    D = np.linalg.norm(Xb[:, None] - Xb[None], axis=2)
    Dr = np.linalg.norm(Rb[:, None] - Rb[None], axis=2)
    m = Dr > ring
    i = np.argmin(np.where(m, D, np.inf))
    return float(D.ravel()[i]), Rb[i // len(bv)].tolist(), Rb[i % len(bv)].tolist()
