"""Triangle-mesh helpers for cloth export: a conforming uniform split (finer simulation mesh that keeps the shape
and maps a state on exactly) and Loop subdivision (a smooth render mesh). numpy only, no Isaac/USD imports."""

from __future__ import annotations

import numpy as np


def edges_of(tri: np.ndarray) -> np.ndarray:
    """Unique undirected edges (sorted pairs) of a triangle list."""
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    return np.unique(np.sort(e, axis=1), axis=0)


def median_edge(points: np.ndarray, tri: np.ndarray) -> float:
    e = edges_of(tri)
    return float(np.median(np.linalg.norm(points[e[:, 0]] - points[e[:, 1]], axis=1))) if len(e) else 0.0


def split_factor(points: np.ndarray, tri: np.ndarray, target_edge_m: float, max_k: int = 6) -> int:
    """Edges are split into k parts: k = round(median edge / target), at least 1."""
    if not target_edge_m or target_edge_m <= 0 or not len(tri):
        return 1
    return int(max(1, min(max_k, round(median_edge(points, tri) / float(target_edge_m)))))


def uniform_split(tri: np.ndarray, n_vertices: int, k: int):
    """Split every edge into ``k`` parts and every triangle into ``k*k`` (conforming: a shared edge gets the same
    new vertices from both sides; orientation kept). Original vertices keep their indices; new ones follow.

    Returns ``(new_tri, parents, weights)``: each new vertex ``n_vertices + i`` is
    ``sum(weights[i, j] * x[parents[i, j]])`` (barycentric in its source triangle), so any per-vertex quantity
    (rest shape, current state, velocities) maps on exactly and the piecewise-linear surface is unchanged.
    """
    tri = np.asarray(tri, np.int64).reshape(-1, 3)
    if k <= 1:
        return tri.copy(), np.zeros((0, 3), np.int64), np.zeros((0, 3))
    parents: list[tuple[int, int, int]] = []
    weights: list[tuple[float, float, float]] = []
    edge_vertices: dict[tuple[int, int], list[int]] = {}

    def new(p, w) -> int:
        parents.append(p)
        weights.append(w)
        return n_vertices + len(parents) - 1

    def on_edge(a: int, b: int, t_steps: int) -> int:
        """The vertex ``t_steps / k`` of the way from a to b."""
        if t_steps == 0:
            return a
        if t_steps == k:
            return b
        lo, hi = (a, b) if a < b else (b, a)
        key = (lo, hi)
        if key not in edge_vertices:
            edge_vertices[key] = [new((lo, hi, hi), (1.0 - s / k, s / k, 0.0)) for s in range(1, k)]
        s = t_steps if a == lo else k - t_steps
        return edge_vertices[key][s - 1]

    out = []
    for v0, v1, v2 in tri:
        v0, v1, v2 = int(v0), int(v1), int(v2)
        grid: dict[tuple[int, int], int] = {}
        for i in range(k + 1):
            for j in range(k + 1 - i):
                if j == 0:
                    g = on_edge(v0, v1, i)
                elif i == 0:
                    g = on_edge(v0, v2, j)
                elif i + j == k:
                    g = on_edge(v1, v2, j)
                else:
                    g = new((v0, v1, v2), ((k - i - j) / k, i / k, j / k))
                grid[(i, j)] = g
        for i in range(k):
            for j in range(k - i):
                out.append((grid[(i, j)], grid[(i + 1, j)], grid[(i, j + 1)]))
                if i + j < k - 1:
                    out.append((grid[(i + 1, j)], grid[(i + 1, j + 1)], grid[(i, j + 1)]))
    return np.asarray(out, np.int64), np.asarray(parents, np.int64).reshape(-1, 3), np.asarray(weights).reshape(-1, 3)


def apply_split(x: np.ndarray, parents: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Per-vertex values on the split mesh (originals first, then the new vertices)."""
    x = np.asarray(x, np.float64)
    if not len(parents):
        return x.copy()
    extra = np.einsum("nj,nj...->n...", weights, x[parents])
    return np.concatenate([x, extra])


def loop_subdivide(points: np.ndarray, tri: np.ndarray, levels: int = 1):
    """Loop subdivision with boundary (crease) rules: a smooth surface over the mesh. Returns (points, tri).
    Boundary vertices stay on the boundary curve; the result approximates the smooth limit surface."""
    p = np.asarray(points, np.float64)
    t = np.asarray(tri, np.int64).reshape(-1, 3)
    for _ in range(int(levels)):
        n = len(p)
        e_all = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        opp = np.concatenate([t[:, 2], t[:, 0], t[:, 1]])
        es = np.sort(e_all, axis=1)
        uniq, inv, counts = np.unique(es, axis=0, return_inverse=True, return_counts=True)
        inv = inv.reshape(-1)
        ne = len(uniq)
        # Edge points.
        opp_sum = np.zeros((ne, 3))
        np.add.at(opp_sum, inv, p[opp])
        interior = counts == 2
        ep = 0.5 * (p[uniq[:, 0]] + p[uniq[:, 1]])
        ep[interior] = 0.375 * (p[uniq[interior, 0]] + p[uniq[interior, 1]]) + 0.125 * opp_sum[interior]
        # Vertex points.
        boundary_edge = counts == 1
        is_bv = np.zeros(n, bool)
        is_bv[uniq[boundary_edge].ravel()] = True
        nb_sum = np.zeros((n, 3))
        valence = np.zeros(n)
        np.add.at(nb_sum, uniq[:, 0], p[uniq[:, 1]])
        np.add.at(nb_sum, uniq[:, 1], p[uniq[:, 0]])
        np.add.at(valence, uniq.ravel(), 1)
        bnb_sum = np.zeros((n, 3))
        be = uniq[boundary_edge]
        np.add.at(bnb_sum, be[:, 0], p[be[:, 1]])
        np.add.at(bnb_sum, be[:, 1], p[be[:, 0]])
        vp = p.copy()
        val = np.maximum(valence, 1)
        beta = np.where(val == 3, 3.0 / 16.0, 3.0 / (8.0 * val))
        inner = ~is_bv & (valence > 0)
        vp[inner] = (1.0 - val[inner, None] * beta[inner, None]) * p[inner] + beta[inner, None] * nb_sum[inner]
        vp[is_bv] = 0.75 * p[is_bv] + 0.125 * bnb_sum[is_bv]
        # Faces: each triangle -> 4.
        m = inv.reshape(3, -1).T + n  # edge vertex of (0,1), (1,2), (2,0) per triangle
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        ab, bc, ca = m[:, 0], m[:, 1], m[:, 2]
        t = np.concatenate([np.stack([a, ab, ca], 1), np.stack([ab, b, bc], 1), np.stack([ca, bc, c], 1),
                            np.stack([ab, bc, ca], 1)])
        p = np.concatenate([vp, ep])
    return p, t


def vertex_normals(points: np.ndarray, tri: np.ndarray) -> np.ndarray:
    p = np.asarray(points, np.float64)
    t = np.asarray(tri, np.int64).reshape(-1, 3)
    fn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    vn = np.zeros_like(p)
    for c in range(3):
        np.add.at(vn, t[:, c], fn)
    ln = np.linalg.norm(vn, axis=1, keepdims=True)
    return vn / np.where(ln > 0, ln, 1.0)
