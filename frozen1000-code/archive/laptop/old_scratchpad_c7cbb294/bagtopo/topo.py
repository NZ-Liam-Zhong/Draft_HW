"""Topology + layer gap of every surface deformable in a shipped Isaac export (scene.usda text, no pxr needed).
Usage: python3 topo.py <scene.usda> [names...]   -> one JSON line per sheet
 components, boundary loops (edges used by one triangle), Euler chi; class:
   closed (no boundary) | pouch (1 comp, 1 loop, two layers) | tube (1 comp, 2 loops) | sheet (1 loop, single layer)
   | two_sheets (2 comps) | other
 layer gap: for each vertex, distance to the nearest vertex >= 4 edges away in the mesh graph whose position lies
 along the vertex normal (|cos| > 0.7) = the facing layer; reported for rest shape and exported state, split into
 mouth (<= 2 edges from a boundary) and interior; 'facing' = share of vertices whose normal ray meets the sheet again within 20 cm.
"""
import json, re, sys
from collections import defaultdict, deque
import numpy as np
txt = open(sys.argv[1]).read()
want = set(sys.argv[2:])
def arr(blk, key, n):
    j = blk.find(key)
    if j < 0: return None
    k = blk.index("\n", j)
    return np.array([tuple(map(float, m)) for m in re.findall(r"\(" + ", ".join([r"([^,()]+)"] * n) + r"\)", blk[j:k])])
for m in re.finditer(r'def Mesh "([^"]+)" \(\n\s*prepend apiSchemas = \[[^\]]*OmniPhysicsSurfaceDeformableSimAPI', txt):
    name = m.group(1)
    if want and name not in want and not any(name.startswith(w) for w in want): continue
    blk = txt[m.start(): txt.find("\n        }\n", m.start())]
    R = arr(blk, "omniphysics:restShapePoints", 3); P = arr(blk, "point3f[] points", 3)
    T = arr(blk, "omniphysics:restTriVtxIndices", 3)
    if R is None or T is None or P is None: continue
    T = T.astype(int); n = len(R)
    # edges
    ec = defaultdict(int); adj = defaultdict(set)
    for a, b, c in T:
        for u, v in ((a, b), (b, c), (c, a)):
            ec[(min(u, v), max(u, v))] += 1; adj[u].add(v); adj[v].add(u)
    bedges = [e for e, k in ec.items() if k == 1]; nonman = sum(1 for k in ec.values() if k > 2)
    bv = defaultdict(list)
    for u, v in bedges: bv[u].append(v); bv[v].append(u)
    seen = set(); loops = 0
    for s in bv:
        if s in seen: continue
        loops += 1; q = [s]
        while q:
            x = q.pop()
            if x in seen: continue
            seen.add(x); q += bv[x]
    seen = set(); comps = 0
    for s in range(n):
        if s in seen or s not in adj: continue
        comps += 1; q = [s]
        while q:
            x = q.pop()
            if x in seen: continue
            seen.add(x); q += list(adj[x])
    chi = n - len(ec) + len(T)
    # graph distance to boundary
    db = np.full(n, 99); dq = deque()
    for v in bv: db[v] = 0; dq.append(v)
    while dq:
        x = dq.popleft()
        for y in adj[x]:
            if db[y] > db[x] + 1: db[y] = db[x] + 1; dq.append(y)
    # graph distance (<4) neighbourhoods
    def ring(v, k=3):
        out = {v}; fr = {v}
        for _ in range(k):
            fr = {y for x in fr for y in adj[x]} - out; out |= fr
        return out
    def gaps(X):
        """per vertex: distance along its normal (either side) to the first triangle of the same sheet that does
        not touch its 3-ring (ray cast, Moller-Trumbore) = the gap to the facing layer"""
        nrm = np.zeros_like(X)
        fn = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])
        for i in range(3): np.add.at(nrm, T[:, i], fn)
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
        A, B, C = X[T[:, 0]], X[T[:, 1]], X[T[:, 2]]
        e1, e2 = B - A, C - A
        g = np.full(n, np.inf)
        for v in range(n):
            r = ring(v)
            ok = ~np.isin(T, list(r)).any(axis=1)
            best = np.inf
            for d in (nrm[v], -nrm[v]):
                pv = np.cross(d, e2); det = np.einsum("ij,ij->i", e1, pv)
                good = ok & (np.abs(det) > 1e-14)
                inv = np.where(good, 1.0 / np.where(good, det, 1), 0)
                tv = X[v] - A; u = np.einsum("ij,ij->i", tv, pv) * inv
                qv = np.cross(tv, e1); w = (qv @ d) * inv; t = np.einsum("ij,ij->i", e2, qv) * inv
                hit = good & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 1e-6)
                if hit.any(): best = min(best, float(t[hit].min()))
            g[v] = best
        return g
    def st(g, sel):
        x = g[sel & np.isfinite(g) & (g < 0.2)]
        return [round(float(np.min(x)) * 1000, 2), round(float(np.median(x)) * 1000, 2), round(float(np.percentile(x, 90)) * 1000, 2)] if len(x) else None
    out = {"sheet": name, "n_pts": n, "n_tris": len(T), "components": comps, "boundary_loops": loops,
           "boundary_edges": len(bedges), "nonmanifold_edges": nonman, "euler": chi}
    for lab, X in (("rest", R), ("state", P)):
        g = gaps(X)
        out[f"facing_share_{lab}"] = round(float(np.mean(np.isfinite(g) & (g < 0.2))), 3)
        out[f"gap_mm_{lab}_mouth"] = st(g, db <= 2)
        out[f"gap_mm_{lab}_interior"] = st(g, db > 2)
    two_layer = out["facing_share_rest"] > 0.5
    if comps >= 2: cls = "two_sheets" if comps == 2 else f"{comps}_pieces"
    elif loops == 0: cls = "closed"
    elif loops == 1: cls = "pouch(1 mouth)" if two_layer else "single_sheet"
    elif loops == 2: cls = "tube(2 openings)" if two_layer else "sheet_with_hole"
    else: cls = f"{loops}_openings"
    out["class"] = cls
    ext = R.max(0) - R.min(0); out["rest_extent_mm"] = [round(float(v) * 1000, 1) for v in ext]
    print(json.dumps(out))
