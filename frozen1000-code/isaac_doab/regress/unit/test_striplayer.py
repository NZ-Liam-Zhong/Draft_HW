import sys, types
import numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import level1 as l1
g = np.linspace(-0.08, 0.08, 33)
bottom = np.array([[x, y, 0.0] for x in g for y in np.linspace(-0.1, 0.1, 21)])
top = bottom + [0, 0, 0.0035]  # a flat bag: two films 3.5 mm apart at the start
P = np.vstack([bottom, top])
strip_top = np.array([0.0, -0.1, 0.0045])  # a seal strip riding the top film's lip
idx = l1._own_layer_nearest(P, strip_top, 8)
print("STRIPTEST a top-lip strip fits only top-film points", "PASS" if (idx >= len(bottom)).all() else f"FAIL {idx}")
strip_bot = np.array([0.0, -0.1, -0.001])
idx2 = l1._own_layer_nearest(P, strip_bot, 8)
print("STRIPTEST a bottom-lip strip fits only bottom-film points", "PASS" if (idx2 < len(bottom)).all() else f"FAIL {idx2}")
# goal: the mouth opened -- the top film lifted 22 mm; the strip must follow its layer exactly
W = np.vstack([bottom, top + [0, 0, 0.022]])
R, t = l1._kabsch(P[idx], W[idx])
moved = R @ strip_top + t
print("STRIPTEST with the mouth opened 22 mm the top strip lands on its layer (<1 mm)",
      "PASS" if np.linalg.norm(moved - (strip_top + [0, 0, 0.022])) < 1e-3 else f"FAIL {moved}")
one = np.array([[x, y, 0.0] for x in g for y in np.linspace(-0.1, 0.1, 21)])
idx3 = l1._own_layer_nearest(one, np.array([0.0, -0.1, 0.001]), 8)
print("STRIPTEST a single-layer sheet: plain nearest points", "PASS" if len(idx3) == 8 else f"FAIL {idx3}")
