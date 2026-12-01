# reka_cover_clip.py ASSETS : clip the cover disc pieces that hull across the ear (stud) holes,
# and add a small wedge piece per clipped piece so the disc outline outside the hole is kept.
# Ear hole: centre (+-0.043, 0), hull radius 4.9 mm (the ear pieces' inner edge). Stud radius 3.9 mm -> 1.0 mm clearance.
import json, sys, numpy as np, trimesh
from scipy.spatial import ConvexHull
A = sys.argv[1]; XH = 0.0381; RH = 0.0049; HZ = 0.0025
def poly(f):
    v = np.array([list(map(float, l.split()[1:4])) for l in open(f) if l.startswith("v ")]); return v[v[:, 2] < 0][:, :2]
def clip(P, sx):  # keep sx*x <= XH (Sutherland-Hodgman on the hull-ordered polygon)
    P = P[ConvexHull(P).vertices]; out = []
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]; ia, ib = sx * a[0] <= XH + 1e-12, sx * b[0] <= XH + 1e-12
        if ia: out.append(a)
        if ia != ib: t = (sx * XH - a[0]) / (b[0] - a[0]); out.append(a + t * (b - a))
    return np.array(out)
def write(P2, f):
    V = np.vstack([np.c_[P2, -HZ * np.ones(len(P2))], np.c_[P2, HZ * np.ones(len(P2))]])
    trimesh.convex.convex_hull(V).export(f)
g = json.load(open(A + "/geometry.json")); new = []
for n in ["cover_c00", "cover_c05", "cover_c06", "cover_c11"]:
    P = poly(f"{A}/{n}.obj"); sx = np.sign(P[:, 0].mean()); sy = np.sign(P[:, 1].mean())
    r = np.linalg.norm(P, axis=1); o = P[np.argsort(-r)[:2]]  # outer edge (disc radius 44 mm)
    o0 = o[np.argmin(abs(o[:, 1]))]; o1 = o[np.argmax(abs(o[:, 1]))]
    C = clip(P, sx); write(C, f"{A}/{n}.obj")
    xe = o0[0] + (o1[0] - o0[0]) * (RH / abs(o1[1] - o0[1]))  # outer edge at |y| = hole radius
    W = np.array([[sx * XH, sy * RH], [xe, sy * RH], [o1[0], o1[1]]])
    write(W, f"{A}/{n}_wedge.obj"); new.append(f"assets/{n}_wedge.obj")
    print(n, "clipped", C.round(5).tolist(), "wedge", W.round(5).tolist())
g["cover"] = g["cover"] + new; json.dump(g, open(A + "/geometry.json", "w"), indent=2)
