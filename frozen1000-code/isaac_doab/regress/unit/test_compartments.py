import sys, types, math, numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
comps = [{"xy_ranges": [-0.03, y - 0.02, 0.03, y + 0.02], "z_range": [0, 0.05]} for y in (-0.08, -0.04, 0.0, 0.04, 0.08)]
def qz(a): return np.array([0, 0, math.sin(a / 2), math.cos(a / 2)])
vr = [1, 0, 0]
def pick(a, o=1):
    return de.Scene._pick_compartment(comps, [0.5, 0.2, 0.8], qz(a), vr, o)[0]
r = {}
r["bin along world x (yaw -90): compartment 1 = most negative x"] = pick(-math.pi / 2) == 0
r["rotated 180 deg: index flips to the other end"] = pick(math.pi / 2) == 4
r["ordinal 2 follows the order"] = pick(-math.pi / 2, 2) == 1 and pick(math.pi / 2, 2) == 3
r["middle of 5"] = pick(-math.pi / 2, "middle") == 2
try:
    pick(0.0); r["pointing along the view axis -> unmeasurable"] = False
except de.Unmeasurable:
    r["pointing along the view axis -> unmeasurable"] = True
r["yawed 80 deg: resolves (centres ~7 mm apart)"] = pick(math.radians(80)) in (0, 4)
for k, v in r.items(): print("COMPTEST", k, "PASS" if v else "FAIL")
