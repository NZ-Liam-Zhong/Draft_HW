"""overlap.py stage.usda manifest.json: for each seal strip, separation (SAT, OBB) to every other strip of any seal,
negative = overlapping at t=0; and which unfiltered pairs are within contact range."""
import sys, json, itertools, numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
st = Usd.Stage.Open(sys.argv[1]); man = json.load(open(sys.argv[2])); cache = UsdGeom.XformCache(0)
def obb(path):
    c = st.GetPrimAtPath(path + "/collider"); m = cache.GetLocalToWorldTransform(c)
    M = np.array(m).T  # column-vector convention
    A = M[:3, :3]; h = np.linalg.norm(A, axis=0); R = A / h  # size 2 cube -> half = scale
    return M[:3, 3], R, h
def sep(a, b):
    (ca, Ra, ha), (cb, Rb, hb) = a, b; d = cb - ca; best = -1e9
    axes = [Ra[:, i] for i in range(3)] + [Rb[:, i] for i in range(3)]
    axes += [np.cross(Ra[:, i], Rb[:, j]) for i in range(3) for j in range(3)]
    for L in axes:
        n = np.linalg.norm(L)
        if n < 1e-9: continue
        L = L / n; ra = np.sum(ha * np.abs(Ra.T @ L)); rb = np.sum(hb * np.abs(Rb.T @ L))
        best = max(best, abs(d @ L) - ra - rb)
    return best
strips = []
for d in man["mechanisms"]:
    if d["type"] == "seal":
        for k in range(len(d["params"]["points"])):
            for s in ("bottom", "top"): strips.append((d["name"], k, s, f"/root/Mechanisms/{d[chr(110)+chr(97)+chr(109)+chr(101)]}/{s}_{k}"))
B = {p: obb(p) for *_, p in strips}
for (n1, k1, s1, p1), (n2, k2, s2, p2) in itertools.combinations(strips, 2):
    if n1 == n2 and k1 == k2: continue  # the pair: filtered
    g = sep(B[p1], B[p2])
    if g < 2e-3: print(f"{n1}/{s1}_{k1} vs {n2}/{s2}_{k2}: sep {g*1e3:+.2f} mm")
