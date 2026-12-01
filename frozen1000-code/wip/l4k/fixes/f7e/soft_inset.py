"""Soft bodies that start in contact: inset each one clear of the other (dev/foam, 2026-11-07).

RoboSimStudio's SuperDex rests one soft body on another *at or inside* its surface: on a deformable SDF collider the
penalty starts at the surface (``contact_threshold`` / ``contact_padding`` have no effect there) and the smoothing
puts the resting contact 0.3-0.45 x ``contact_smoothing`` inside (019fe9aa's 6 mm foam pads: 0.05-0.10 mm deep at the
twin's 0.2 mm, 0.67-0.85 mm at the engine's 5 mm default; 0.008-0.016 mm with the dev bridge's 2e-5 m cap).

PhysX (Isaac 6.2, GPU, TGS, volume deformables) blasts volume deformables that start interpenetrating or much closer
than their rest distance. Measured on 15 of those pads stacked (worst point motion, 1.5 s, production isaac_check):
  RSS-settled (overlap 0.01-0.09 mm), restOffset 0 / 5e-5 / 2e-4 / 5e-4 m:  0.69 / 1.79 / 3.87 / 5.60 m (all fail)
  authored gaps, restOffset 5e-4 m: gap 0.1 / 0.2 / 0.4 / 0.8 / 1.2 mm -> 0.24 / 1.73 m fail; 0.030 / 0.004 / 0.008 m
  authored gap 0.2 mm, restOffset 5e-5 m: 0.006 m (pass); restOffset 0: 3.96 m (fail: 0 is not usable)
  RSS-settled, inset clear by 0.2 mm + restOffset 0.05 mm: 3.02 m (fail); by 0.4 mm + 0.1 mm: 0.0056 m (strict pass)

So the exporter measures, for every pair of volume deformables, how deep each one's vertices sit inside the other's
tetrahedra, and shrinks each overlapping body about its centroid, along its own principal axes, by half the overlap
plus half of ``RSS_SOFT_INSET_CLEAR_M`` (default 0.4 mm), current *and* rest shape alike (shrinking the current shape
alone left the pads 2 % compressed; they sprang back and blew the stack apart). Then every volume body near another
gets restOffset = ``RSS_SOFT_VOLUME_REST_SHARE`` (0.25) x its clearance (floor 2.5e-5 m), never more than before.
Nothing moves in the twin. ``RSS_SOFT_INSET=0`` / ``RSS_SOFT_VOLUME_REST_FIT=0`` turn the two steps off. A body is
never shrunk by more than ``MAX_STRAIN`` of a half-extent; deeper overlaps (a pad that tunnelled into another in the
settle) are left as they are and reported.
"""

from __future__ import annotations

import numpy as np

MAX_STRAIN = 0.25


def _surface_tris(tets: np.ndarray) -> np.ndarray:
    faces = np.concatenate([tets[:, [0, 1, 2]], tets[:, [0, 1, 3]], tets[:, [0, 2, 3]], tets[:, [1, 2, 3]]])
    key = np.sort(faces, axis=1)
    _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    return faces[cnt[inv.reshape(-1)] == 1]


def _closest_dist(p: np.ndarray, a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Distance from p[k] to triangle (a[k], b[k], c[k]) (Ericson, Real-Time Collision Detection 5.1.5)."""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = p - b
    d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = p - c
    d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    out = np.empty_like(p)
    done = np.zeros(len(p), bool)

    def put(m, q):
        m = m & ~done
        out[m] = q[m]
        done[m] = True

    with np.errstate(divide="ignore", invalid="ignore"):
        put((d1 <= 0) & (d2 <= 0), a)
        put((d3 >= 0) & (d4 <= d3), b)
        v = np.where(np.abs(d1 - d3) > 0, d1 / (d1 - d3), 0.0)
        put((vc <= 0) & (d1 >= 0) & (d3 <= 0), a + v[:, None] * ab)
        put((d6 >= 0) & (d5 <= d6), c)
        w = np.where(np.abs(d2 - d6) > 0, d2 / (d2 - d6), 0.0)
        put((vb <= 0) & (d2 >= 0) & (d6 <= 0), a + w[:, None] * ac)
        den = (d4 - d3) + (d5 - d6)
        w = np.where(np.abs(den) > 0, (d4 - d3) / den, 0.0)
        put((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), b + w[:, None] * (c - b))
        s = va + vb + vc
        s = np.where(np.abs(s) > 0, s, 1.0)
        put(np.ones(len(p), bool), a + ab * (vb / s)[:, None] + ac * (vc / s)[:, None])
    return np.linalg.norm(p - out, axis=1)


def _inside(pts: np.ndarray, x: np.ndarray, tets: np.ndarray, tol: float = 1e-9) -> np.ndarray:
    """Which of ``pts`` lie inside any tetrahedron (x[tets])."""
    from scipy.spatial import cKDTree

    if not len(pts) or not len(tets):
        return np.zeros(len(pts), bool)
    v = x[tets]  # (T, 4, 3)
    cen = v.mean(1)
    rad = np.linalg.norm(v - cen[:, None], axis=2).max(1)
    T = np.concatenate([v[:, 1:] - v[:, :1]], axis=1).transpose(0, 2, 1)  # (T, 3, 3): columns e1, e2, e3
    ok = np.abs(np.linalg.det(T)) > 1e-18
    Tinv = np.zeros_like(T)
    Tinv[ok] = np.linalg.inv(T[ok])
    hits = cKDTree(cen).query_ball_point(pts, r=float(rad.max()) + 1e-9)
    out = np.zeros(len(pts), bool)
    for i, cand in enumerate(hits):
        if not cand:
            continue
        cand = np.asarray(cand)
        cand = cand[ok[cand]]
        lam = np.einsum("tij,tj->ti", Tinv[cand], pts[i] - v[cand, 0])
        l0 = 1.0 - lam.sum(1)
        if ((lam >= -tol).all(1) & (l0 >= -tol)).any():
            out[i] = True
    return out


def _depth(pa: np.ndarray, xb: np.ndarray, tb: np.ndarray, trib: np.ndarray) -> float:
    """Deepest a vertex of A sits inside body B [m] (0 when none is inside)."""
    lo, hi = xb.min(0), xb.max(0)
    near = np.flatnonzero((pa >= lo).all(1) & (pa <= hi).all(1))
    if not len(near):
        return 0.0
    ins = near[_inside(pa[near], xb, tb)]
    if not len(ins):
        return 0.0
    a, b, c = xb[trib[:, 0]], xb[trib[:, 1]], xb[trib[:, 2]]
    best = 0.0
    for i in ins:
        p = np.repeat(pa[i][None], len(trib), axis=0)
        best = max(best, float(_closest_dist(p, a, b, c).min()))
    return best


def _shrink(p: np.ndarray, delta: float) -> np.ndarray | None:
    """``p`` shrunk about its centroid along its own principal axes by ``delta`` per side (None: too thin)."""
    p = np.asarray(p, np.float64)
    c = p.mean(0)
    _, _, vt = np.linalg.svd(p - c, full_matrices=False)
    loc = (p - c) @ vt.T
    half = np.maximum(np.abs(loc).max(0), 1e-12)
    if delta > MAX_STRAIN * half.min():
        return None
    return c + (loc * ((half - delta) / half)) @ vt


MERGED_SHARE = 0.9


def _half_min(p: np.ndarray) -> float:
    c = p - p.mean(0)
    _, _, vt = np.linalg.svd(c, full_matrices=False)
    return float(np.abs(c @ vt.T).max(0).min())


def _merged(pa: np.ndarray, xb: np.ndarray, tb: np.ndarray) -> bool:
    """Whether body A sits (mostly) inside body B: one that tunnelled into another in the settle (019fe9aa variant:
    outer_stack_foam_14 came to rest inside outer_stack_foam_13, vertices <= 0.94 mm apart, 66 % of them inside; the
    stack was blasted 5.7 m). Merged = centroids closer than half the thinner body's smallest half-extent, or >= 90 %
    of A's vertices inside or on B."""
    if np.linalg.norm(pa.mean(0) - xb.mean(0)) < 0.5 * min(_half_min(pa), _half_min(xb)):
        return True
    lo, hi = xb.min(0) - 1e-6, xb.max(0) + 1e-6
    near = np.flatnonzero((pa >= lo).all(1) & (pa <= hi).all(1))
    if len(near) < MERGED_SHARE * len(pa):
        return False
    return int(_inside(pa[near], xb, tb, tol=1e-6).sum()) >= MERGED_SHARE * len(pa)


def inset_overlaps(bodies: dict, clear: float = 4e-4, rests: dict | None = None) -> tuple[dict, dict, dict]:
    """``bodies``: name -> (points (N,3) world, tets (M,4) local indices); ``rests``: name -> rest points. Returns
    (new points, new rest points, report) for the bodies that moved. Each overlapping body is shrunk about its centroid
    along its principal axes by ``max over partners (overlap/2) + clear/2`` (capped at MAX_STRAIN of a half-extent),
    and its rest shape by the same amount, so it starts thinner but unstrained: shrunk alone (0.06 mm on a 6 mm pad,
    2 % strain) the pads sprang back and blew the stack apart."""
    names = [n for n, (p, t) in bodies.items() if len(p) >= 4 and len(t) and np.isfinite(p).all()]
    tris = {n: _surface_tris(np.asarray(bodies[n][1])) for n in names}
    lo = {n: bodies[n][0].min(0) for n in names}
    hi = {n: bodies[n][0].max(0) for n in names}
    need: dict[str, float] = {}
    pairs, too_deep, merged = [], [], []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if (lo[a] > hi[b] + 1e-6).any() or (lo[b] > hi[a] + 1e-6).any():
                continue
            pa, ta = bodies[a]
            pb, tb = bodies[b]
            if _merged(pa, pb, tb) or _merged(pb, pa, ta):
                merged.append((a, b))
                continue
            d = max(_depth(pa, pb, tb, tris[b]), _depth(pb, pa, ta, tris[a]))
            if d <= 0.0:
                continue
            pairs.append((a, b, d))
            for n in (a, b):
                need[n] = max(need.get(n, 0.0), 0.5 * d + 0.5 * clear)
    moved, moved_rest = {}, {}
    report = {"pairs": len(pairs), "max_overlap_m": max((d for *_, d in pairs), default=0.0), "bodies": {},
              "too_deep": too_deep, "merged": merged}
    for n, delta in need.items():
        q = _shrink(bodies[n][0], delta)
        r = _shrink(rests[n], delta) if rests is not None and n in rests else None
        if q is None or (rests is not None and n in rests and r is None):
            too_deep.append(n)
            continue
        moved[n] = q
        if r is not None:
            moved_rest[n] = r
        report["bodies"][n] = round(float(delta), 7)
    return moved, moved_rest, report


def clearances(bodies: dict, reach: float = 1.5e-3) -> dict:
    """name -> smallest vertex-to-surface distance [m] to any other body within ``reach`` (inf if none)."""
    from scipy.spatial import cKDTree

    names = [n for n, (p, t) in bodies.items() if len(p) >= 4 and len(t) and np.isfinite(p).all()]
    tris = {n: _surface_tris(np.asarray(bodies[n][1])) for n in names}
    lo = {n: bodies[n][0].min(0) - reach for n in names}
    hi = {n: bodies[n][0].max(0) + reach for n in names}
    out = {n: float("inf") for n in names}

    def one_way(pa, xb, trib):
        a, b, c = xb[trib[:, 0]], xb[trib[:, 1]], xb[trib[:, 2]]
        cen = (a + b + c) / 3.0
        rad = np.max(np.stack([np.linalg.norm(x - cen, axis=1) for x in (a, b, c)]), axis=0)
        lists = cKDTree(cen).query_ball_point(pa, r=reach + float(rad.max()))
        pi = np.fromiter((i for i, l in enumerate(lists) for _ in l), np.int64)
        if not len(pi):
            return float("inf")
        ti = np.fromiter((t for l in lists for t in l), np.int64)
        return float(_closest_dist(pa[pi], a[ti], b[ti], c[ti]).min())

    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if (lo[a] > hi[b]).any() or (lo[b] > hi[a]).any():
                continue
            d = min(one_way(bodies[a][0], bodies[b][0], tris[b]), one_way(bodies[b][0], bodies[a][0], tris[a]))
            out[a] = min(out[a], d)
            out[b] = min(out[b], d)
    return out


def _closest_point(p: np.ndarray, a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Closest point to p[k] on triangle (a[k], b[k], c[k]) (Ericson 5.1.5; the point _closest_dist measures to)."""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = p - b
    d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = p - c
    d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    out = np.empty_like(p)
    done = np.zeros(len(p), bool)

    def put(m, q):
        m = m & ~done
        out[m] = q[m]
        done[m] = True

    with np.errstate(divide="ignore", invalid="ignore"):
        put((d1 <= 0) & (d2 <= 0), a)
        put((d3 >= 0) & (d4 <= d3), b)
        v = np.where(np.abs(d1 - d3) > 0, d1 / (d1 - d3), 0.0)
        put((vc <= 0) & (d1 >= 0) & (d3 <= 0), a + v[:, None] * ab)
        put((d6 >= 0) & (d5 <= d6), c)
        w = np.where(np.abs(d2 - d6) > 0, d2 / (d2 - d6), 0.0)
        put((vb <= 0) & (d2 >= 0) & (d6 <= 0), a + w[:, None] * ac)
        den = (d4 - d3) + (d5 - d6)
        w = np.where(np.abs(den) > 0, (d4 - d3) / den, 0.0)
        put((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), b + w[:, None] * (c - b))
        s = va + vb + vc
        s = np.where(np.abs(s) > 0, s, 1.0)
        put(np.ones(len(p), bool), a + ab * (vb / s)[:, None] + ac * (vc / s)[:, None])
    return out


def _rotation_to(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """R of the best rigid fit dst ~ R (src - mean) + mean' (Kabsch)."""
    a, b = src - src.mean(0), dst - dst.mean(0)
    u, _, vt = np.linalg.svd(b.T @ a)
    return u @ np.diag([1.0, 1.0, np.sign(np.linalg.det(u @ vt))]) @ vt


def inset_local(bodies: dict, clear: float = 4e-4, rests: dict | None = None, passes: int = 4):
    """Clear overlapping volume bodies by moving only the vertices that sit inside another body (fixer 7e, 2026-11-14).

    ``inset_overlaps`` shrinks a whole body about its centroid by half the deepest overlap plus half the clearance on
    every side, so a body touching others only where it overlaps also pulls back from every other face. In a stack
    that opens a gap of up to ~2 x the overlap at each layer, and the stack drops by their sum at the start of the run
    (898c69ae, 20 packets, overlaps <= 1.8 mm: the top layer fell 9.5 mm in the first 0.25 s in Isaac). Here each
    vertex of A inside B goes to ``clear`` outside B's surface along the way out (and B's inside A likewise, and any vertex nearer than ``clear``), and the
    rest shape is displaced by the same amount (rotated into the rest frame), so the body starts unstrained, as with
    the shrink, with a local dent of at most the overlap where SuperDex rested it inside its neighbour. Gaps elsewhere
    stay as built. Returns (new points, new rest points, report) like ``inset_overlaps``; a body whose largest move
    exceeds ``MAX_STRAIN`` of its smallest half-extent is reported in ``too_deep`` and left for the shrink."""
    names = [n for n, (p, t) in bodies.items() if len(p) >= 4 and len(t) and np.isfinite(p).all()]
    tets = {n: np.asarray(bodies[n][1]) for n in names}
    tris = {n: _surface_tris(tets[n]) for n in names}
    pts = {n: np.asarray(bodies[n][0], np.float64).copy() for n in names}
    disp = {n: np.zeros_like(pts[n]) for n in names}
    pairs, deepest, merged = set(), 0.0, []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            pa, pb = pts[a], pts[b]
            if (pa.min(0) > pb.max(0) + 1e-6).any() or (pb.min(0) > pa.max(0) + 1e-6).any():
                continue
            if _merged(pa, pb, tets[b]) or _merged(pb, pa, tets[a]):
                merged.append((a, b))
    skip = {x for ab in merged for x in ab}
    for _ in range(passes):
        moved = False
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                if a in skip or b in skip:
                    continue
                for x, y in ((a, b), (b, a)):
                    P, Q = pts[x], pts[y]
                    lo, hi = Q.min(0) - 2 * clear, Q.max(0) + 2 * clear
                    near = np.flatnonzero((P >= lo).all(1) & (P <= hi).all(1))
                    if not len(near):
                        continue
                    inside = _inside(P[near], Q, tets[y])
                    ta, tb, tc = Q[tris[y][:, 0]], Q[tris[y][:, 1]], Q[tris[y][:, 2]]
                    for v, isin in zip(near, inside):
                        p = np.repeat(P[v][None], len(ta), axis=0)
                        cp = _closest_point(p, ta, tb, tc)
                        d = np.linalg.norm(cp - p, axis=1)
                        k = int(np.argmin(d))
                        if not isin and d[k] >= clear - 1e-9:
                            continue
                        pairs.add((min(x, y), max(x, y)))
                        if isin:
                            deepest = max(deepest, float(d[k]))
                            way = cp[k] - P[v]  # out of y, through its nearest face
                        else:
                            way = P[v] - cp[k]  # already out: further along the same line
                        n = np.linalg.norm(way)
                        if n < 1e-12:
                            way = np.cross(tb[k] - ta[k], tc[k] - ta[k])
                            n_out = np.linalg.norm(way)
                            way = way / max(n_out, 1e-12)
                            n = 0.0
                        else:
                            way = way / n
                        target = cp[k] + way * clear
                        step = target - P[v]
                        P[v] = target
                        disp[x][v] += step
                        moved = True
        if not moved:
            break
    report = {"mode": "local", "pairs": len(pairs), "max_overlap_m": deepest, "bodies": {}, "moved_vertices": {},
              "too_deep": [], "merged": merged}
    new_pts, new_rest = {}, {}
    for n in names:
        mv = np.linalg.norm(disp[n], axis=1)
        if not mv.any():
            continue
        if mv.max() > MAX_STRAIN * _half_min(np.asarray(bodies[n][0])):
            report["too_deep"].append(n)
            continue
        new_pts[n] = pts[n]
        if rests is not None and n in rests:
            r = np.asarray(rests[n], np.float64)
            R = _rotation_to(np.asarray(bodies[n][0], np.float64), r)
            new_rest[n] = r + disp[n] @ R.T
        report["bodies"][n] = round(float(mv.max()), 7)
        report["moved_vertices"][n] = int((mv > 0).sum())
    return new_pts, new_rest, report
