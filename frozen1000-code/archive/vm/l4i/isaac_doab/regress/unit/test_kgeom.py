import sys, types, math
import numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
def qz(deg):
    h = math.radians(deg) / 2; return [0, 0, math.sin(h), math.cos(h)]
class Cyl:
    """jar b at (1,0,0) yawed 90 deg; pen a: a 0.01 x 0.01 x 0.1 box"""
    def __init__(s, pa, qa=(0, 0, 0, 1)): s.pa, s.qa = np.asarray(pa, float), list(qa)
    def body_of(s, n): return "/" + n
    def prim_of(s, n): return "/" + n
    def deformable_of(s, n): return None
    def pose(s, p): return (np.array([1.0, 0, 0]), qz(90)) if p == "/jar" else (s.pa, s.qa)
    def points(s, n, full=False):
        L = np.array([[x, y, z] for x in (-0.005, 0.005) for y in (-0.005, 0.005) for z in (0.0, 0.1)])
        return L @ de.qmat(s.qa).T + s.pa
    def origin(s, n): return s.pa
    def landmark(s, n, local): return de.qmat(s.qa) @ np.asarray(local, float) + s.pa
args = {"a": "pen", "b": "jar", "region": "body-local cylinder", "radius": 0.04, "z_min": 0.002, "z_max": 0.116,
        "samples": "eight collider bounding-box corners"}
v, d = de.Scene._cylinder_containment(Cyl([1.01, 0.0, 0.01]), "pen", "jar", args)
print("KGEOMTEST cylinder: pen standing in the jar -> 1.0", "PASS" if v == 1.0 else f"FAIL {v} {d}")
v, d = de.Scene._cylinder_containment(Cyl([1.0, 0.0, 0.05]), "pen", "jar", args)
print("KGEOMTEST cylinder: pen poking out of the top -> 0.5", "PASS" if v == 0.5 else f"FAIL {v} {d}")
v, d = de.Scene._cylinder_containment(Cyl([1.0, 0.06, 0.01]), "pen", "jar", args)
print("KGEOMTEST cylinder: pen beside the jar -> 0.0", "PASS" if v == 0.0 else f"FAIL {v} {d}")
v, d = de.Scene._cylinder_containment(Cyl([1.0, 0.0, -0.1]), "pen", "jar",
                                      {"a": "pen", "b": "jar", "point_a": [0, 0, 0.14], "radius_b": 0.032, "z_range_b": [0.004, 0.088]})
print("KGEOMTEST cylinder: point_a landmark with radius_b / z_range_b", "PASS" if v == 1.0 and d["samples"] == "point_a" else f"FAIL {v} {d}")
seen = {}
class Rec:
    robot = "/root/Robots"
    def _check_name_collapse(s, args): pass
    def _value(s, m, args): seen["args"] = args; return 1.0, {}
    def __getattr__(s, n): raise AttributeError(n)
def via_measure(m, args, units=None):
    seen.clear(); r = de.Scene.measure(Rec(), {"measure": m, "args": args, "op": ">=", "value": 0.0, "units": units})
    return r, seen.get("args")
r, got = via_measure("upright", {"a": "panel", "axis": [0, 0, 1], "reference_axis": [0, 1, 0]})
print("KGEOMTEST upright reference_axis -> world_axis", "PASS" if got and got.get("world_axis") == [0, 1, 0] and "reference_axis" not in got else f"FAIL {r} {got}")
r, got = via_measure("upright", {"a": "nut", "b": "caster", "axis_a": [0, 0, 1], "axis_b": [0, 0, 1], "relative_axis_angle": True}, "rad")
print("KGEOMTEST upright relative_axis_angle (rad, with b) accepted as the angle branch", "PASS" if got and "relative_axis_angle" not in got else f"FAIL {r}")
r, got = via_measure("upright", {"a": "nut", "relative_axis_angle": True}, None)
print("KGEOMTEST upright relative_axis_angle without b / units -> unmeasurable", "PASS" if got is None and r.get("pass") is None else f"FAIL {r}")
try:
    # the real _value with a recorder for its recursive call
    real = de.Scene._value
    class R3:
        info, _units = {}, None
        def _value(s, m, args): seen["args"] = args; return 1.0, {}
        def __getattr__(s, n): raise AttributeError(n)
    real(R3(), "containment", {"a": "paper", "b": "tray", "ranges": [-0.1, -0.2, 0.1, 0.1], "z_range": [0.005, 0.06]})
    g = seen.get("args") or {}
    ok = isinstance(g.get("region"), dict) and g["region"]["ranges"] == [-0.1, -0.2, 0.1, 0.1] and "ranges" not in g
    print("KGEOMTEST top-level ranges/z_range -> region relative to b", "PASS" if ok else f"FAIL {g}")
except Exception as e:
    print("KGEOMTEST top-level ranges/z_range -> region relative to b", f"FAIL {type(e).__name__}: {e}")
class R4:
    info, _units = {}, None
    def box(s, reg): seen["box"] = reg; raise RuntimeError("stop")
    def __getattr__(s, n): raise AttributeError(n)
def frame_case(fr):
    seen.clear()
    try:
        de.Scene._value(R4(), "containment", {"a": "ring", "b": "tray", "region": {"ranges": [-0.1, -0.1, 0.1, 0.1]}, "frame": fr})
    except de.Unmeasurable:
        return "refused"
    except RuntimeError:
        return seen["box"].get("frame")
print("KGEOMTEST containment frame 'b' with a region dict = region relative to b", "PASS" if frame_case("b") == "tray" else f"FAIL {frame_case('b')}")
print("KGEOMTEST containment frame naming another body -> unmeasurable", "PASS" if frame_case("shelf") == "refused" else f"FAIL {frame_case('shelf')}")
