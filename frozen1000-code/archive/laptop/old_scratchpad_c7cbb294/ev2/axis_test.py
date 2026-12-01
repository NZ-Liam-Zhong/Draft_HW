import sys, numpy as np, types
sys.path.insert(0, sys.argv[1]); import importlib
src = open(sys.argv[1] + "/doab_eval.py").read()
# pull just the helper via a minimal fake object
ns = {}
import re
de = types.SimpleNamespace()
def subsample(pts, n):
    pts = np.asarray(pts, float).reshape(-1, 3)
    return pts if len(pts) <= n else pts[np.linspace(0, len(pts) - 1, n).astype(int)]
LAYER_AXIS_SNAP_DEG = 30.0
code = src[src.index("    def _layer_axis_ref"):]
code = code[:code.index("\n    def ", 10)]
import textwrap
exec(textwrap.dedent(code), {"np": np, "subsample": subsample, "LAYER_AXIS_SNAP_DEG": 30.0}, ns)
class O: pass
d = sys.argv[2]
for f in sys.argv[3:]:
    o = O(); P = np.load(d + "/" + f).reshape(-1, 3)
    print(f, len(P), "axis", ns["_layer_axis_ref"](o, "x", P, np.array([0, 0, 1.0])))
