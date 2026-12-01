import sys, types, itertools
import numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
class A_:
    def __init__(s, v): s.v = v
    def Get(s): return s.v
    def __bool__(s): return s.v is not None
class Pr:
    def __init__(s, at): s.at = at
    def GetAttribute(s, n): return A_(s.at.get(n))
class St:
    def __init__(s, at): s.at = at
    def GetPrimAtPath(s, p): return Pr(s.at)
class S:
    def __init__(s, V, at): s.V, s.stage = np.asarray(V, float), St(at)
    def deformable_of(s, a): return "/pts"
    def deform_points(s, p): return s.V
def cube_tets(o, h):
    """6 Kuhn tets of the cube at o with side h; returns verts, tets"""
    V = [np.asarray(o) + h * np.array(c) for c in itertools.product((0, 1), repeat=3)]
    idx = {c: i for i, c in enumerate(itertools.product((0, 1), repeat=3))}
    T = []
    for perm in itertools.permutations(range(3)):
        p = [0, 0, 0]; path = [tuple(p)]
        for ax in perm:
            p[ax] = 1; path.append(tuple(p))
        T.append([idx[c] for c in path])
    return V, T
# an L of two 4 cm cubes (a bent band's cross-section): its bounding box has an empty corner
V1, T1 = cube_tets((0, 0, 0), 0.04); V2, T2 = cube_tets((0.04, 0, 0), 0.04); V3, T3 = cube_tets((0, 0, 0.04), 0.04)
V = V1 + V2 + V3; T = T1 + [[i + 8 for i in t] for t in T2] + [[i + 16 for i in t] for t in T3]
sc = S(V, {"tetVertexIndices": np.asarray(T).ravel().tolist()})
film = [[0.06, 0.02, 0.06],   # the empty corner of the L's box: wrapping film, NOT inside
        [0.02, 0.02, 0.02],   # pushed into the solid
        [0.0995, 0.02, 0.02]] # 0.5 mm under the far face: contact, not penetration
n = de.Scene._film_inside_deformable(sc, "band", film)
print("FILMDEFTEST tet item: corner film not counted, deep point counted, surface contact not counted", "PASS" if n == 1 else f"FAIL {n}")
print("FILMDEFTEST tet item: film only in the box corner -> 0 (was counted by the one-box test)",
      "PASS" if de.Scene._film_inside_deformable(sc, "band", film[:1]) == 0 else "FAIL")
# a closed surface: the L's outer boundary as quads, from the tets' boundary faces
faces = {}
for t in T:
    for f in itertools.combinations(t, 3):
        key = tuple(sorted(f)); faces[key] = faces.get(key, 0) + 1
Vn = np.asarray(V); # merge duplicate vertices
uniq, inv = np.unique(np.round(Vn, 9), axis=0, return_inverse=True)
bf = {}
for t in T:
    for f in itertools.combinations(t, 3):
        k = tuple(sorted(inv[list(f)])); bf[k] = bf.get(k, 0) + 1
tri = [k for k, c in bf.items() if c == 1]
# orient outward
cen = uniq.mean(axis=0); F = []
tet_c = {tuple(sorted(inv[list(f)])): Vn[t].mean(axis=0) for t in T for f in itertools.combinations(t, 3)}
for k in tri:
    a, b, c = uniq[list(k)]
    nrm = np.cross(b - a, c - a)
    F.append(list(k) if nrm @ (a - tet_c[k]) > 0 else [k[0], k[2], k[1]])
sc2 = S(uniq, {"faceVertexCounts": [3] * len(F), "faceVertexIndices": np.asarray(F).ravel().tolist()})
n2 = de.Scene._film_inside_deformable(sc2, "band", film)
print("FILMDEFTEST closed surface item: corner film 0, deep point 1, contact 0", "PASS" if n2 == 1 else f"FAIL {n2}")
sheet = S([[0, 0, 0], [0.1, 0, 0], [0.1, 0.1, 0], [0, 0.1, 0]], {"faceVertexCounts": [4], "faceVertexIndices": [0, 1, 2, 3]})
print("FILMDEFTEST open sheet item encloses nothing", "PASS" if de.Scene._film_inside_deformable(sheet, "band", [[0.05, 0.05, 0.0]]) == 0 else "FAIL")
