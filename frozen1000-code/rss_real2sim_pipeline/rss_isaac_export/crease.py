"""Plastic hinge (crease) for PhysX surface deformables: RoboSimStudio's paper crease rule, carried by the rest shape.

RoboSimStudio (robosimstudio_materials/paper.py, ``_crease_kernel``) keeps a rest dihedral per hinge (interior edge)
and, every substep, where the bend has gone more than ``yield_angle`` past it, carries the rest angle toward the bend:
``rest += plastic_rate * (excess - sign(excess) * yield_angle)``, then ``rest -= plastic_recovery * dt * rest``.
Every hinge of a paper sheet yields, not only scored rows: a crease is wherever the sheet was bent hard.

PhysX 110.4 (Isaac 6.2) takes a surface deformable's rest dihedrals from its rest shape (``restBendAnglesDefault =
restShapeDefault``) or zero (``flatDefault``); explicit ``restAdjTriPairs`` / ``restBendAngles`` are parsed but have
no effect (probe 2026-11-13, l4g ~/rss/fixes/f7/probe.out), and rest attributes edited while it simulates are not
re-read. So a crease is carried here as a NEW REST SHAPE: the points whose triangles keep their rest edge lengths
(in-plane rest unchanged) and whose dihedrals are the new rest angles -- the shape the sheet springs back to once
let go. It is found by least squares (edge lengths stiff, dihedrals soft), starting from the current shape.

Used by the exporter (a sheet RoboSimStudio creased before export) and by the Isaac runtime (``CreaseRuntime`` in
crease_runtime.py: a fold made in Isaac).
"""
from __future__ import annotations

import numpy as np

# The prim attributes the exporter writes on a creasing sheet's simulation mesh (RoboSimStudio's material values).
ATTR_YIELD = "rss:crease:yieldAngle"          # rad; 0 (or absent) = elastic, no crease
ATTR_RATE = "rss:crease:plasticRate"          # share of the excess kept per RoboSimStudio substep, (0, 1]
ATTR_RECOVERY = "rss:crease:plasticRecovery"  # 1/s: a crease relaxing back toward flat
ATTR_SUBSTEP = "rss:crease:substepS"          # RoboSimStudio's substep [s] (for a rate below 1)
ATTR_FLAT = "rss:crease:flatRest"             # True: the rest angles are 0 (zero_rest_angle) until a crease forms


def hinges(tri: np.ndarray) -> np.ndarray:
    """Interior edges of a triangle mesh -> int rows (t1, t2, a, b, c, d): edge a->b as wound in t1, c the vertex
    of t1 off the edge, d the vertex of t2 off it. A non-manifold edge (3+ triangles) pairs its first two."""
    first: dict = {}
    out = []
    for ti, (x, y, z) in enumerate(np.asarray(tri, np.int64)):
        for a, b, c in ((x, y, z), (y, z, x), (z, x, y)):
            k = (min(a, b), max(a, b))
            if k in first:
                f = first.pop(k)
                if f is not None:
                    t1, a1, b1, c1 = f
                    out.append((t1, ti, a1, b1, c1, c))
                    first[k] = None
            else:
                first[k] = (ti, a, b, c)
    return np.asarray(out, np.int64).reshape(-1, 6)


def dihedral(P: np.ndarray, H: np.ndarray) -> np.ndarray:
    """Signed bend at each hinge [rad], 0 flat; the sign tells which way it folds (the same convention for rest and
    current, which is all the rule needs)."""
    a, b, c, d = (P[H[:, i]] for i in (2, 3, 4, 5))
    e = b - a
    e = e / (np.linalg.norm(e, axis=1, keepdims=True) + 1e-30)
    n1 = np.cross(b - a, c - a)
    n2 = np.cross(d - a, b - a)
    n1 = n1 / (np.linalg.norm(n1, axis=1, keepdims=True) + 1e-30)
    n2 = n2 / (np.linalg.norm(n2, axis=1, keepdims=True) + 1e-30)
    return np.arctan2((np.cross(n1, n2) * e).sum(1), (n1 * n2).sum(1))


def wrap(x):
    return (np.asarray(x) + np.pi) % (2 * np.pi) - np.pi


def plastic_update(bend: np.ndarray, rest: np.ndarray, yield_angle: float, rate: float = 1.0,
                   recovery: float = 0.0, dt: float = 0.0, substeps: int = 1) -> tuple[np.ndarray, np.ndarray]:
    """RoboSimStudio's crease rule over ``substeps`` substeps at a held bend. Returns (new rest, mask of the hinges
    whose rest moved by the yield rule)."""
    rest = np.asarray(rest, float).copy()
    if yield_angle <= 0:
        return rest, np.zeros(len(rest), bool)
    ex = wrap(bend - rest)
    m = np.abs(ex) > yield_angle
    if m.any():
        # rate r per substep at a held bend: the excess past the yield shrinks by (1 - r) each substep
        kept = 1.0 - (1.0 - min(max(rate, 0.0), 1.0)) ** max(int(substeps), 1)
        rest[m] = rest[m] + kept * (ex[m] - np.sign(ex[m]) * yield_angle)
    if recovery > 0 and dt > 0:
        rest = rest * max(0.0, 1.0 - recovery * dt)
    return rest, m


def edges_of(tri: np.ndarray) -> np.ndarray:
    e = np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    e.sort(1)
    return np.unique(e, axis=0)


def dihedral_grad(P: np.ndarray, H: np.ndarray) -> np.ndarray:
    """d(dihedral)/d(a, b, c, d) for each hinge -> (m, 4, 3); checked against finite differences."""
    a, b, c, d = (P[H[:, i]] for i in (2, 3, 4, 5))
    e = b - a
    le = np.linalg.norm(e, axis=1, keepdims=True) + 1e-30
    eh = e / le
    n1 = np.cross(b - a, c - a)
    n2 = np.cross(d - a, b - a)
    u1 = n1 / ((n1 * n1).sum(1, keepdims=True) + 1e-30)
    u2 = n2 / ((n2 * n2).sum(1, keepdims=True) + 1e-30)
    dot = lambda x, y: (x * y).sum(1, keepdims=True)  # noqa: E731
    ga = dot(b - c, eh) * u1 + dot(b - d, eh) * u2
    gb = -dot(a - c, eh) * u1 - dot(a - d, eh) * u2
    return np.stack([ga, gb, -le * u1, -le * u2], 1)


def rest_shape_for(target: np.ndarray, H: np.ndarray, E: np.ndarray, L: np.ndarray, X0: np.ndarray,
                   iters: int = 40) -> tuple[np.ndarray, dict]:
    """Points with edge lengths L (rows E) and dihedrals ``target`` at hinges H, from X0, by least squares
    (analytic sparse Jacobian). Returns (points, report: worst edge-length error [m], worst dihedral error [rad])."""
    from scipy.sparse import csr_matrix

    X0 = np.asarray(X0, float)
    n = len(X0)
    lh = np.linalg.norm(X0[H[:, 2]] - X0[H[:, 3]], axis=1)
    wl = 30.0 / np.maximum(L, 1e-6)  # stretch: stiff (relative); the in-plane stiffness dwarfs bending
    wh = np.sqrt(lh / max(float(np.median(lh)), 1e-9))
    ne, nh = len(E), len(H)

    def fun(z):
        X = z.reshape(-1, 3)
        r1 = wl * (np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1) - L)
        r2 = wh * wrap(dihedral(X, H) - target)
        return np.concatenate([r1, r2])

    rows_e = np.repeat(np.arange(ne), 6)
    cols_e = (3 * np.repeat(E, 3, axis=1) + np.tile([0, 1, 2], 2)[None]).reshape(-1)
    rows_h = ne + np.repeat(np.arange(nh), 12)
    cols_h = (3 * np.repeat(H[:, 2:], 3, axis=1) + np.tile([0, 1, 2], 4)[None]).reshape(-1)
    rows, cols = np.concatenate([rows_e, rows_h]), np.concatenate([cols_e, cols_h])

    def jac(z):
        X = z.reshape(-1, 3)
        dv = X[E[:, 0]] - X[E[:, 1]]
        u = dv / (np.linalg.norm(dv, axis=1, keepdims=True) + 1e-30) * wl[:, None]
        ve = np.concatenate([u, -u], 1).reshape(-1)
        vh = (dihedral_grad(X, H) * wh[:, None, None]).reshape(-1)
        return csr_matrix((np.concatenate([ve, vh]), (rows, cols)), shape=(ne + nh, 3 * n))

    # Levenberg-Marquardt with a sparse direct solve (scipy's trf/lsmr took minutes on a 3k-vertex carton)
    from scipy.sparse import identity
    from scipy.sparse.linalg import spsolve
    z, lam, nfev = X0.reshape(-1).copy(), 1e-6, 0
    r = fun(z)
    cost = float(r @ r)
    for _ in range(iters):
        J = jac(z)
        A = (J.T @ J).tocsc()
        g = J.T @ r
        while True:
            nfev += 1
            dz = spsolve(A + lam * (identity(A.shape[0], format="csc") * max(float(A.diagonal().mean()), 1e-12)), -g)
            r2 = fun(z + dz)
            c2 = float(r2 @ r2)
            if c2 < cost or lam > 1e6:
                break
            lam *= 10.0
        if c2 >= cost:
            break
        z, r, done = z + dz, r2, cost - c2 < 1e-12 * max(cost, 1e-30)
        cost, lam = c2, max(lam / 10.0, 1e-9)
        if done or cost < 1e-14:
            break

    class sol:  # noqa: N801
        pass
    sol.x, sol.nfev = z, nfev
    X = sol.x.reshape(-1, 3)
    rep = {"edge_err_max_m": float(np.abs(np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1) - L).max()),
           "bend_err_max_rad": float(np.abs(wrap(dihedral(X, H) - target)).max()), "nfev": int(sol.nfev)}
    return X, rep


def region(H: np.ndarray, moved: np.ndarray, n: int, rings: int = 2) -> np.ndarray:
    """Vertices of the hinges whose rest moved, grown by ``rings`` hinge-neighbourhoods: where the solve may move."""
    adj = [set() for _ in range(n)]
    for row in H:
        q = row[2:]
        for u in q:
            adj[u].update(int(x) for x in q)
    sel = np.zeros(n, bool)
    sel[H[moved][:, 2:].reshape(-1)] = True
    for _ in range(rings):
        nb = sel.copy()
        for u in np.flatnonzero(sel):
            nb[list(adj[u])] = True
        sel = nb
    return sel


def crease_rest_shape(R: np.ndarray, tri: np.ndarray, X: np.ndarray, rest_angles: np.ndarray | None,
                      yield_angle: float, rate: float = 1.0, recovery: float = 0.0, dt: float = 0.0,
                      substeps: int = 1, H: np.ndarray | None = None, E: np.ndarray | None = None):
    """One plastic step for a sheet with rest shape R (its in-plane rest) and rest angles ``rest_angles`` (None: the
    rest shape's own dihedrals) at current shape X. Returns (new rest shape or None if nothing yielded, new rest
    angles, report)."""
    H = hinges(tri) if H is None else H
    E = edges_of(tri) if E is None else E
    rest = dihedral(R, H) if rest_angles is None else np.asarray(rest_angles, float)
    new, moved = plastic_update(dihedral(X, H), rest, yield_angle, rate, recovery, dt, substeps)
    if not moved.any() and not (recovery > 0 and dt > 0):
        return None, rest, {"yielded": 0}
    L = np.linalg.norm(R[E[:, 0]] - R[E[:, 1]], axis=1)
    # Start from the current shape (its folds are where the new rest is), but where nothing yielded the rest angle
    # is unchanged, so the solve springs the elastic part back.
    Rn, rep = rest_shape_for(new, H, E, L, X)
    rep.update(yielded=int(moved.sum()), max_set_rad=float(np.abs(wrap(new - rest)).max()))
    return Rn, new, rep
