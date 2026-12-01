import sys, types
import numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import level1 as l1
rng = np.random.default_rng(0)
W = rng.normal(size=(60, 3)) * 0.05
T = np.array([rng.choice(60, 4, replace=False) for _ in range(150)])
class A:
    def __init__(s, v): s.v = v
    def Get(s): return s.v
    def __bool__(s): return True
class Pr:
    def __init__(s, tets): s.t = tets
    def GetAttribute(s, n): return A(s.t) if (n == "tetVertexIndices" and s.t is not None) else None
class St:
    def __init__(s, tets): s.t = tets
    def GetPrimAtPath(s, p): return Pr(s.t)
class Sc:
    def __init__(s, P, tets): s.P, s.stage = P, St(tets)
    def deform_points(s, p): return s.P
th = 0.7; R = np.array([[np.cos(th), -np.sin(th), 0], [np.sin(th), np.cos(th), 0], [0, 0, 1]])
r = l1._written_shape_report(Sc(W @ R.T + [0.3, 0, 0.1], T.ravel().tolist()), "/x", W)
print("COLLAPSETEST rigidly moved goal shape is kept", "PASS" if (r.get("collapsed") is False and r["aligned_err_p95_m"] < 1e-6) else f"FAIL {r}")
r = l1._written_shape_report(Sc(W * 0.81, T.ravel().tolist()), "/x", W)
print("COLLAPSETEST uniformly shrunk TetMesh is collapsed", "PASS" if (r.get("collapsed") is True and abs(r["tet_volume_ratio_median"] - 0.81 ** 3) < 1e-3) else f"FAIL {r}")
r = l1._written_shape_report(Sc(W * 0.81, None), "/x", W)
print("COLLAPSETEST surface mesh: no tet verdict, error reported", "PASS" if ("collapsed" not in r and r["aligned_err_p95_m"] > 0.001) else f"FAIL {r}")
