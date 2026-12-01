"""Clearances between the soft pieces of a scene, as exported (dev, 2026-11-07).

PhysX rests two deformables ``restOffset_a + restOffset_b`` apart and a deformable on a rigid collider
``restOffset_soft + restOffset_rigid`` (the exporter leaves rigid rest offsets at 0). RoboSimStudio's VBD/SuperDex
pack soft pieces closer than the exporter's fixed soft rest offset (0.5 mm cap: 1.0 mm between two pieces): 2.3 mm
paper strips stacked 0.4 mm apart start 0.6 mm inside each other in Isaac and are blasted metres away.

``soft_clearances`` measures, for every soft piece, the smallest distance from it to any other soft piece (point to
triangle, both ways) in the state being exported, so the exporter can give each piece a rest offset that fits the gap
it actually starts with.
"""

from __future__ import annotations

import numpy as np


def _closest_on_tris(p: np.ndarray, a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Distance from points p[k] to triangles (a[k], b[k], c[k]) (Ericson, Real-Time Collision Detection 5.1.5)."""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = p - b
    d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = p - c
    d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4
    vb = d5 * d2 - d1 * d6
    vc = d1 * d4 - d3 * d2
    out = np.empty_like(p)
    done = np.zeros(len(p), bool)

    def put(mask, q):
        m = mask & ~done
        out[m] = q[m]
        done[m] = True

    put((d1 <= 0) & (d2 <= 0), a)
    put((d3 >= 0) & (d4 <= d3), b)
    with np.errstate(divide="ignore", invalid="ignore"):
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
        v, w = vb / s, vc / s
        put(np.ones(len(p), bool), a + ab * v[:, None] + ac * w[:, None])
    return np.linalg.norm(p - out, axis=1)


def _one_way(pts: np.ndarray, verts: np.ndarray, tris: np.ndarray, reach: float) -> float:
    """Smallest distance from any of ``pts`` to the triangle mesh (verts, tris), if under ``reach``; else inf."""
    from scipy.spatial import cKDTree

    if not len(pts):
        return float("inf")
    if tris is None or not len(tris):  # no surface: points only
        d, _ = cKDTree(verts).query(pts, k=1, distance_upper_bound=reach)
        return float(np.min(d))
    a, b, c = verts[tris[:, 0]], verts[tris[:, 1]], verts[tris[:, 2]]
    cen = (a + b + c) / 3.0
    rad = np.max(np.stack([np.linalg.norm(x - cen, axis=1) for x in (a, b, c)]), axis=0)
    tree = cKDTree(cen)
    lists = tree.query_ball_point(pts, r=reach + float(rad.max()))
    pi = np.fromiter((i for i, l in enumerate(lists) for _ in l), np.int64)
    if not len(pi):
        return float("inf")
    ti = np.fromiter((t for l in lists for t in l), np.int64)
    best = float("inf")
    for s in range(0, len(pi), 200000):
        sl = slice(s, s + 200000)
        d = _closest_on_tris(pts[pi[sl]], a[ti[sl]], b[ti[sl]], c[ti[sl]])
        best = min(best, float(d.min()))
    return best if best < reach else float("inf")


def soft_clearances(pieces: dict, reach: float = 4e-3) -> dict:
    """``pieces``: name -> (points (N,3), triangles (M,3) or None). Returns name -> (gap [m], nearest name);
    gap is inf when nothing else is within ``reach``. Non-finite pieces are skipped (gap inf)."""
    names = [n for n, (p, _) in pieces.items() if len(p) and np.isfinite(p).all()]
    lo = {n: pieces[n][0].min(0) - reach for n in names}
    hi = {n: pieces[n][0].max(0) + reach for n in names}
    out = {n: (float("inf"), None) for n in pieces}
    if len(names) < 2:
        return out
    L = np.array([lo[n] for n in names]); H = np.array([hi[n] for n in names])
    for i, ni in enumerate(names):
        cand = np.where((L[i + 1:] <= H[i]).all(1) & (H[i + 1:] >= L[i]).all(1))[0] + i + 1
        pi_, ti_ = pieces[ni]
        for j in cand:
            nj = names[j]
            pj, tj = pieces[nj]
            d = min(_one_way(np.asarray(pi_, float), np.asarray(pj, float), None if tj is None else np.asarray(tj), reach),
                    _one_way(np.asarray(pj, float), np.asarray(pi_, float), None if ti_ is None else np.asarray(ti_), reach))
            if d < out[ni][0]:
                out[ni] = (d, nj)
            if d < out[nj][0]:
                out[nj] = (d, ni)
    return out
