import sys, types
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
class F:
    robot = "/root/Robots"
    def __getattr__(self, n):
        raise AttributeError(n)
def run(m, args):
    try:
        r = de.Scene.measure(F(), {"measure": m, "args": args, "op": ">=", "value": 0.0})
    except AttributeError:
        return "reached measurement"
    return r
for m in sorted(de.MEASURE_ARGS):
    r = run(m, {"a": "x", "b": "y", "radius_zz": 0.1})
    ok = isinstance(r, dict) and r.get("pass") is None and "radius_zz" in str(r.get("detail"))
    print(f"UNKARGTEST {m}: unknown key -> unmeasurable", "PASS" if ok else f"FAIL {r}")
for m, args in (("upright", {"a": "x", "absolute": True}), ("distance", {"a": "x", "b": "y", "point": "body_origin"}),
                ("height", {"a": "x", "frame": "work_surface"}), ("containment", {"a": "x", "b": "y", "region": "r"})):
    r = run(m, args)
    reached = r == "reached measurement" or "_check_name_collapse" in str((r or {}).get("detail"))  # past the guard
    print(f"UNKARGTEST {m}: known / default-restating {sorted(args)} not refused", "PASS" if reached else f"FAIL {r}")
