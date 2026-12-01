import sys, types
import numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
class S:
    robot = "/root/Robots"
    surface = np.array([0.0, 0.0, 0.75]); info = {}; _units = "m"
    def __init__(s): s._cur_value = None
    def _check_name_collapse(s, a): pass
    def origin(s, a): return np.array([0.0, 0.0, 0.750])
    def deformable_of(s, a): return None
    def body_of(s, a): return "/b"
    def _value(s, m, args): return de.Scene._value(s, m, args)
    def __getattr__(s, n): raise AttributeError(n)
r = de.Scene.measure(S(), {"measure": "height", "args": {"a": "pan", "frame": "world"}, "op": ">=", "value": 0.745, "units": "m"})
print("HWTEST height frame world: world z read (0.75 >= 0.745 passes)", "PASS" if r.get("pass") is True and abs(r["value"] - 0.75) < 1e-9 else f"FAIL {r}")
r = de.Scene.measure(S(), {"measure": "height", "args": {"a": "pan"}, "op": ">=", "value": -0.005, "units": "m"})
print("HWTEST height without frame: above the work surface (0.0 >= -0.005)", "PASS" if r.get("pass") is True and abs(r["value"]) < 1e-9 else f"FAIL {r}")
