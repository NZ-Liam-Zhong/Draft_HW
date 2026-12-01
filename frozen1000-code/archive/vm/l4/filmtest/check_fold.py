"""Sharpest rest crease of each surface deformable in a bundle (what the patch's fold rule sees).
Usage: python3 check_fold.py <scene.usda>   (plain python3 with numpy; parses the usda text)"""
import re, sys, numpy as np
s = open(sys.argv[1]).read()
def arr(blk, key, n):
    j = blk.index(key); k = blk.index("\n", j)
    return np.array([tuple(map(float, m)) for m in re.findall(r"\(([^,()]+)" + r", ([^,()]+)" * (n - 1) + r"\)", blk[j:k])])
def maxdih(p, tri):
    n = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-18)
    e = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1); f = np.tile(np.arange(len(tri)), 3)
    o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]; same = np.all(e[1:] == e[:-1], axis=1)
    a, b = f[:-1][same], f[1:][same]
    return float(np.degrees(np.arccos(np.clip(np.sum(n[a] * n[b], axis=1), -1, 1))).max())
for m in re.finditer(r'def Mesh "([^"]+)" \(\n\s*prepend apiSchemas = \[[^\]]*OmniPhysicsSurfaceDeformableSimAPI', s):
    blk = s[m.start(): s.find("\n        }\n", m.start())]
    p = arr(blk, "omniphysics:restShapePoints", 3); tri = arr(blk, "omniphysics:restTriVtxIndices", 3).astype(int)
    print(f"{m.group(1):28s} max_rest_crease_deg={maxdih(p, tri):6.1f} restBendAngles={'restShapeDefault' in blk}")
