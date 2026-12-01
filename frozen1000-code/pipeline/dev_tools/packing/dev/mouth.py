"""Bag mouth from the film mesh topology (l2op bag spike, 2026-11-18): open boundary loops of the bag's sim mesh."""
import numpy as np
from collections import defaultdict


def boundary_loops(faces_counts, faces_idx):
    """faces (USD faceVertexCounts / Indices) -> list of boundary loops (vertex index lists)."""
    cnt = defaultdict(int)
    k = 0
    for c in faces_counts:
        f = faces_idx[k:k + c]; k += c
        for i in range(c):
            a, b = int(f[i]), int(f[(i + 1) % c])
            cnt[(min(a, b), max(a, b))] += 1
    nb = defaultdict(list)
    for (a, b), n in cnt.items():
        if n == 1:
            nb[a].append(b); nb[b].append(a)
    loops, seen = [], set()
    for s in list(nb):
        if s in seen:
            continue
        loop, prev, cur = [s], None, s
        seen.add(s)
        while True:
            nx = [v for v in nb[cur] if v != prev and v not in seen]
            if not nx:
                break
            prev, cur = cur, nx[0]
            loop.append(cur); seen.add(cur)
        loops.append(loop)
    return sorted(loops, key=len, reverse=True)


def lips(P, loop, keep=0.6):
    """split a mouth loop into its two lips between the 2 corners (extremes along the mouth line);
    returns (lipA idx, lipB idx, corners, mouth_dir); lips keep the middle `keep` fraction of each arc."""
    L = P[loop]
    c = L.mean(0)
    u, s, vt = np.linalg.svd(L - c)
    d = vt[0]
    t = (L - c) @ d
    i0, i1 = int(np.argmin(t)), int(np.argmax(t))
    n = len(loop)
    def arc(a, b):
        out, i = [], a
        while i != b:
            out.append(i); i = (i + 1) % n
        out.append(b)
        return out
    arcs = [arc(i0, i1), arc(i1, i0)]
    res = []
    for ar in arcs:
        m = len(ar); cut = int(round(m * (1 - keep) / 2))
        res.append([loop[j] for j in ar[cut:m - cut]] or [loop[j] for j in ar])
    return res[0], res[1], (loop[i0], loop[i1]), d
