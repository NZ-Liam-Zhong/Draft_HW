import sys, types, numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
def box(lo, hi):
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)
class S: pass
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
