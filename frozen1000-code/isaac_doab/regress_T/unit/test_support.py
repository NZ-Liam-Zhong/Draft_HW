import sys, types, numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
def box(lo, hi):
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)
class S:
    approx = ""
    def _approximation(self, c): return self.approx
def mk(item_z, floor_xy=(0.0, 0.0)):
    s = S()
    item = box([0.0, 0.0, item_z], [0.05, 0.05, item_z + 0.04])
    floor = box([-0.1 + floor_xy[0], -0.1 + floor_xy[1], 0.70], [0.2 + floor_xy[0], 0.2 + floor_xy[1], 0.75])
    s.parts_of = lambda n: ["/item"]
    s.points = lambda n, full=False: item
    s.colliders = ["/item/c", "/basket/floor"]
    s._collider_points_local = lambda c: ("/basket", floor, floor)
    s.pose = lambda f: (np.zeros(3), np.array([0, 0, 0, 1.0]))
    return s
r1 = de.Scene._support_under(mk(0.751), "item", 0.005)
r2 = de.Scene._support_under(mk(0.77), "item", 0.005)
r3 = de.Scene._support_under(mk(0.751, floor_xy=(0.5, 0.5)), "item", 0.005)
print("SUPTEST resting 1 mm on the floor -> supported", "PASS" if r1.get("body") == "/basket/floor" else f"FAIL {r1}")
print("SUPTEST floating 20 mm above -> not supported", "PASS" if r2.get("body") is None else f"FAIL {r2}")
print("SUPTEST floor not under its footprint -> not supported", "PASS" if r3.get("body") is None else f"FAIL {r3}")
def mk_basket(item_z):
    """a basket: a big floor (z 0.75) whose only vertices are its 4 far corners, and walls up to a 0.85 rim"""
    s = S()
    item = box([0.0, 0.0, item_z], [0.05, 0.05, item_z + 0.04])
    basket = np.array([[x, y, z] for x in (-0.2, 0.25) for y in (-0.2, 0.25) for z in (0.75, 0.85)], float)
    s.parts_of = lambda n: ["/item"]
    s.points = lambda n, full=False: item
    s.colliders = ["/item/c", "/basket/c0"]
    s._collider_points_local = lambda c: ("/basket", basket, basket)
    s.pose = lambda f: (np.zeros(3), np.array([0, 0, 0, 1.0]))
    return s
r4 = de.Scene._support_under(mk_basket(0.751), "item", 0.005)
r5 = de.Scene._support_under(mk_basket(0.77), "item", 0.005)
print("SUPTEST box on a basket floor with no vertex under it (rim above) -> supported (20747e74)", "PASS" if r4.get("body") == "/basket/c0" else f"FAIL {r4}")
print("SUPTEST box 20 mm above that floor -> not supported", "PASS" if r5.get("body") is None else f"FAIL {r5}")
def hull(item_z, approx):
    s = mk_basket(item_z); s.approx = approx; return s
r6 = de.Scene._support_under(hull(0.759, "convexDecomposition"), "item", 0.005)
r7 = de.Scene._support_under(hull(0.759, "none"), "item", 0.005)
r8 = de.Scene._support_under(hull(0.775, "convexDecomposition"), "item", 0.005)
print("SUPTEST 9 mm over a convex-decomposed floor's vertices -> supported (hull slack)", "PASS" if r6.get("body") == "/basket/c0" and r6.get("hull_slack_m") else f"FAIL {r6}")
print("SUPTEST 9 mm over a plain mesh floor -> not supported", "PASS" if r7.get("body") is None else f"FAIL {r7}")
print("SUPTEST 25 mm over a convex-decomposed floor -> not supported", "PASS" if r8.get("body") is None else f"FAIL {r8}")
