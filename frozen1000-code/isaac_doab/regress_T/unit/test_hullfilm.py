"""Release P (fixer 7c, 0ebed0ea): _film_inside_item tests a convexHull mesh collider as its HULL (what PhysX collides
with), every other collider as its box (unchanged)."""
import sys, types
import numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
from scipy.spatial import ConvexHull

R_ = 0.010   # a 20 mm round ring (solid as its hull), 5 mm thick
ang = np.linspace(0, 2 * np.pi, 64, endpoint=False)
ring = np.concatenate([np.c_[R_ * np.cos(ang), R_ * np.sin(ang), np.full(64, z)] for z in (0.0, 0.005)])
lo, hi = ring.min(axis=0), ring.max(axis=0)
eq = ConvexHull(ring).equations


class S:
    def __init__(s, hull):
        s._hull_local = {(("/r",), 0): (eq[:, :3].copy(), eq[:, 3].copy())} if hull else {}
    def deformable_of(s, a): return None
    def body_of(s, a): return "/r"
    def prim_of(s, a): return "/r"
    def pose(s, f): return np.zeros(3), np.array([0, 0, 0, 1.0])
    def parts_of(s, a): return ["/r"]
    def _collider_obbs(s, a): return [(lo, hi, np.zeros(3), np.array([0, 0, 0, 1.0]))]
    _collider_convex = de.Scene._collider_convex


f = lambda sc, pts: de.Scene._film_inside_item(sc, "ring", np.asarray(pts, float))
corner = [0.0085, 0.0085, 0.0025]       # in the box corner, 2 mm outside the round hull
outside = [0.0, 0.0103, 0.0025]         # 0.3 mm outside the hull (and the box)
deep = [0.0, 0.0, 0.0025]               # in the middle of the ring's solid hull
near_in = [0.0, 0.0085, 0.0025]         # 1.5 mm inside the hull's side face
hull, box = S(True), S(False)
print("HULLFILM convexHull: film in the box corner, outside the hull, is NOT inside", "PASS" if f(hull, [corner]) == 0 else "FAIL")
print("HULLFILM convexHull: film just outside the hull is not inside", "PASS" if f(hull, [outside]) == 0 else "FAIL")
print("HULLFILM convexHull: film deep in the hull IS inside", "PASS" if f(hull, [deep]) == 1 else "FAIL")
print("HULLFILM convexHull: film 1.5 mm inside the side face IS inside", "PASS" if f(hull, [near_in]) == 1 else "FAIL")
print("HULLFILM box collider unchanged: corner point counted as before", "PASS" if f(box, [corner]) == 1 else "FAIL")
print("HULLFILM box collider unchanged: deep / outside", "PASS" if f(box, [deep]) == 1 and f(box, [outside]) == 0 else "FAIL")
# a closed hollow (the enclosure rays) of hull colliders: a point inside a 6-sided shell of thin hull plates
pl = []
for ax in range(3):
    for sgn in (-1, 1):
        c = np.zeros(3); c[ax] = sgn * 0.02
        h = np.full(3, 0.02); h[ax] = 0.001
        pl.append(np.array([[c[0] + sx * h[0], c[1] + sy * h[1], c[2] + sz * h[2]] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]))


class Shell(S):
    def __init__(s, drop=None):
        s.pl = [p for i, p in enumerate(pl) if i != drop]
        s._hull_local = {(("/r",), k): (ConvexHull(p).equations[:, :3].copy(), ConvexHull(p).equations[:, 3].copy()) for k, p in enumerate(s.pl)}
    def _collider_obbs(s, a): return [(p.min(axis=0), p.max(axis=0), np.zeros(3), np.array([0, 0, 0, 1.0])) for p in s.pl]


print("HULLFILM closed shell of hull plates: film in its hollow is enclosed", "PASS" if f(Shell(), [[0, 0, 0]]) == 1 else "FAIL")
print("HULLFILM open shell (one plate off): film in its hollow is not enclosed", "PASS" if f(Shell(drop=5), [[0, 0, 0]]) == 0 else "FAIL")
