import sys, types, math
import numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
ring = [[0.03 * math.cos(t), 0.03 * math.sin(t), z] for t in np.linspace(0, 2 * math.pi, 24, endpoint=False) for z in (0.0, 0.2)]
class S:
    colliders = ["/bottle/c0"]
    def parts_of(self, a): return ["/bottle"]
    def _collider_points_local(self, c): return ("/bottle", np.asarray(ring), None)
    def pose(self, f): return np.array([0.0, 0.0, 0.75]), np.array([0, 0, 0, 1.0])
vs = de.Scene._volume_samples(S(), "bottle")
inside = (vs[:, 2] >= 0.75 + 0.0) & (vs[:, 2] <= 0.75 + 0.05)  # the lowest quarter of a 0.2 m bottle
f = inside.mean()
print("VOLTEST volume samples: a cavity holding the lowest 1/4 of an upright bottle reads ~0.25", "PASS" if abs(f - 0.25) < 0.06 else f"FAIL {f}")
r = np.hypot(vs[:, 0], vs[:, 1])
print("VOLTEST samples stay inside the convex hull (no box corners)", "PASS" if r.max() <= 0.0301 else f"FAIL {r.max()}")
out = ((vs[:, 2] >= 0.75 + 0.25) & (vs[:, 2] <= 0.75 + 0.30)).mean()  # a cavity entirely above the bottle
print("VOLTEST a bottle wholly outside the cavity reads 0.0", "PASS" if out == 0.0 else f"FAIL {out}")
side = ((vs[:, 0] >= 0.0) & (vs[:, 0] <= 0.1)).mean()  # a cavity holding only the bottle's +x half
print("VOLTEST a cavity holding half the bottle's width reads ~0.5", "PASS" if abs(side - 0.5) < 0.08 else f"FAIL {side}")
