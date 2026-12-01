"""l1_on.py CREASE_JSON <level1 args>: the private crease level1 (fx7 level1.py = deployed 471fbd16 + crease hook) with
the private crease_runtime, and the exporter's crease attributes injected at load from CREASE_JSON (no re-export)."""
import sys, json, os
from pathlib import Path
F = Path(__file__).resolve().parent
sys.path.insert(0, str(F / "pkg")); sys.path.insert(0, str(F / "lvl1")); sys.path.insert(1, os.path.expanduser("~/rss/isaac_doab"))
cj = json.load(open(sys.argv[1])); argv = sys.argv[2:]
from rss_isaac_export import crease_runtime as CR, crease as C  # private package; level1's later import reuses it
_orig = CR.apply_before_attach
def _inject(stage, *a, **k):
    from pxr import Sdf
    n = 0
    for path, v in cj["sheets"].items():
        prim = stage.GetPrimAtPath(path)
        if not prim or not prim.IsValid():
            print("CREASE_INJECT_MISSING", path, flush=True); continue
        for attr, val in ((C.ATTR_YIELD, v["y"]), (C.ATTR_RATE, v["rate"]), (C.ATTR_RECOVERY, v["rec"])):
            prim.CreateAttribute(attr, Sdf.ValueTypeNames.Float).Set(val)
        prim.CreateAttribute(C.ATTR_FLAT, Sdf.ValueTypeNames.Bool).Set(v["flat"]); n += 1
    print("CREASE_INJECTED", n, flush=True)
    rep = _orig(stage, *a, **k)
    print("CREASE_REPORT", json.dumps([{k2: v2 for k2, v2 in r.items()} for r in rep], default=str), flush=True)
    return rep
CR.apply_before_attach = _inject
import level1
assert Path(level1.__file__).resolve().parent == F / "lvl1", level1.__file__
level1.main(argv)
