import sys, types, math, tempfile, os
import numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
rng = np.random.default_rng(1)
L = rng.normal(size=(50, 3)) * [0.04, 0.08, 0.004]
f = os.path.join(tempfile.mkdtemp(), "case_tets.npz"); np.savez(f, vertices=L)
th = 0.45; R = np.array([[math.cos(th), -math.sin(th), 0], [math.sin(th), math.cos(th), 0], [0, 0, 1]])
t = np.array([0.365, 0.025, 0.7507 - 0.0029])  # settled 2.9 mm below the spec pose
ref = L @ R.T + t
spec = {"kind": "SoftSpec", "asset": f, "pose": [0.365, 0.025, 0.7507], "quat": [0, 0, math.sin(th / 2), math.cos(th / 2)]}
got = de.Scene._soft_start_frame(None, spec, ref)
ok = got is not None and np.allclose(got[0], t, atol=1e-9) and np.allclose(de.qmat(got[1]), R, atol=1e-9)
print("SOFTFRAMETEST start frame = asset rest nodes fitted to the settled start points (not the spec pose)", "PASS" if ok else f"FAIL {got}")
print("SOFTFRAMETEST node-count mismatch -> spec pose kept (None)", "PASS" if de.Scene._soft_start_frame(None, spec, ref[:-1]) is None else "FAIL")
print("SOFTFRAMETEST non-soft spec -> None", "PASS" if de.Scene._soft_start_frame(None, {**spec, "kind": "RigidSpec"}, ref) is None else "FAIL")
