import sys, types
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
class S2:
    def __getattr__(self, n):
        raise AttributeError(n)
def outcome(m, args):
    try:
        de.Scene._value(S2(), m, args); return "ran"
    except de.Unmeasurable:
        return "refused"
    except AttributeError:
        return "accepted"  # got past the argument checks into the measurement
    except Exception as e:
        return f"error {type(e).__name__}"
base = {"a": "x", "b": "y"}
for k in ("pointb", "b_pt", "b_landmark", "endpoint_b", "b_anchor"):
    print("POINTARGTEST misspelled", k, "-> unmeasurable", "PASS" if outcome("distance", {**base, k: [0, 0, 0.1]}) == "refused" else "FAIL")
for k in ("b_point", "a_point", "offset_b", "local_point_a", "b_point_local", "point_b"):
    print("POINTARGTEST alias/known", k, "accepted", "PASS" if outcome("distance", {**base, k: [0, 0, 0.1]}) == "accepted" else "FAIL")
print("POINTARGTEST b_frame body accepted", "PASS" if outcome("distance", {**base, "b_point": [0, 0, 0.1], "b_frame": "body"}) == "accepted" else "FAIL")
print("POINTARGTEST b_frame world -> unmeasurable", "PASS" if outcome("distance", {**base, "b_point": [0, 0, 0.1], "b_frame": "world"}) == "refused" else "FAIL")
import numpy as np
class S3(de.Scene):
    # a stub scene, but the real Scene's helpers (_distance_refuse/_axes_norm, psbug b81f739f) stay reachable
    manifest, info, _units = {}, {}, ""
    def __init__(self): pass
    def landmark(self, name, local): return np.asarray(local, float) + np.array([1.0, 0, 0])
    def origin(self, name): return np.zeros(3)
    def deformable_of(self, name): return None
v, d = de.Scene._value(S3(), "distance", {"a": "x", "b": "y", "b_point": [0, 0, 0.5], "b_frame": "body"})
print("POINTARGTEST b_point measures b's landmark, not its centroid (019fe5d1)", "PASS" if abs(v - np.linalg.norm([1, 0, 0.5])) < 1e-9 else f"FAIL {v} {d}")
