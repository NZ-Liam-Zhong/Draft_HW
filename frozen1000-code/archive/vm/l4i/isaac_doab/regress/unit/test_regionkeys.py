import sys, types
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
box = {"frame": "bin", "xy_ranges": [-0.1, -0.1, 0.1, 0.1], "z_range": [0, 0.1]}
seen = {}
class Rec:
    robot = "/root/Robots"
    def _check_name_collapse(s, a): pass
    def _value(s, m, args): seen["args"] = args; return 1.0, {}
    def __getattr__(s, n): raise AttributeError(n)
def run(args, m="containment"):
    seen.clear()
    r = de.Scene.measure(Rec(), {"measure": m, "args": args, "op": ">=", "value": 0.9})
    return r, seen.get("args")
r, g = run({"a": "x", "b": {**box, "convention": "world-axis offsets", "ybounds_fixer2m": [0, 1], "view_right_source": "cam", "note": "n"}})
print("REGKEYTEST annotation keys in a region dict are allowed", "PASS" if g is not None else f"FAIL {r}")
for k in ("radius", "z_min", "y_range", "shape"):
    r, g = run({"a": "x", "b": {**box, k: 0.05}})
    print(f"REGKEYTEST semantic region key {k} -> unmeasurable", "PASS" if g is None and r.get("pass") is None and k in str(r.get("detail")) else f"FAIL {r}")
r, g = run({"a": "x", "b": {"frame": "bin", "compartments": [{"xy_ranges": [0, 0, 1, 1], "radius": 1}]}})
print("REGKEYTEST semantic key inside a compartment -> unmeasurable", "PASS" if g is None else f"FAIL {g}")
r, g = run({"a": "cam", "b": "plate", "geometry": "collision", "region": {"type": "cylinder", "radius_m": 0.06, "z_min_m": 0.003, "z_max_m": 0.039}})
print("REGKEYTEST region type cylinder (EM1-0369) -> the cylinder containment", "PASS" if g and g.get("radius") == 0.06 and g.get("z_min") == 0.003 and "region" not in g else f"FAIL {r} {g}")
