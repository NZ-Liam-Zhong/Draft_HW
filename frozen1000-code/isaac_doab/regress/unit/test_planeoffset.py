import sys, types
import numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
g = np.linspace(-0.05, 0.05, 11)
bottom = np.array([[x, y, 0.0] for x in g for y in g])
def S(top):
    pts = np.vstack([bottom, top])
    s = types.SimpleNamespace()
    s.manifest = {"particle_sets": {"blank": {"broad_bottom": list(range(len(bottom))), "broad_top": list(range(len(bottom), len(pts)))}}}
    s.deformable_of = lambda n: "/blank"
    s.deform_points = lambda p: pts
    s._particle_set = lambda obj, args, keys: de.Scene._particle_set(s, obj, args, keys)
    return s
args = {"a": "blank", "b": "blank", "method": "plane_offset", "a_set": "broad_top", "b_set": "broad_bottom"}
erect = bottom + [0, 0, 0.054]
v, d = de.Scene._value(S(erect), "height", args)
print("PLANETEST erect sleeve: top 54 mm off the bottom plane", "PASS" if abs(v - 0.054) < 1e-6 else f"FAIL {v}")
sheared = bottom + [0.06, 0, 0.0016]  # collapsed by shear: slid 60 mm sideways, 1.6 mm gap
v, d = de.Scene._value(S(sheared), "height", args)
print("PLANETEST sheared flat sleeve reads its 1.6 mm gap, not the 60 mm slide", "PASS" if abs(v - 0.0016) < 1e-6 else f"FAIL {v}")
try:
    de.Scene._value(S(erect), "height", {**args, "method": "something_else"})
    print("PLANETEST another method stays refused", "FAIL")
except de.Unmeasurable:
    print("PLANETEST another method stays refused", "PASS")
