"""Diagnostic only: run level1's goal and, at the last sample, record each target bag's points around its case."""
import json, os, sys
from pathlib import Path
sys.path.insert(0, os.path.expanduser("~/rss/isaac_doab"))
import numpy as np
import doab_eval as de
import level1
OUT = Path(sys.argv[1]); store = {}
orig = de.Scene.measure_all
def patched(self, checks):
    r = orig(self, checks)
    for i in (1, 2, 3):
        P = np.asarray(self.points(f"bag_{i}", full=True)); c = np.asarray(self.origin(f"case_{i}")[0] if isinstance(self.origin(f"case_{i}"), tuple) else self.origin(f"case_{i}"))
        foot = (np.abs(P[:, 0] - c[0]) < 0.020) & (np.abs(P[:, 1] - c[1]) < 0.018)
        z = P[foot, 2] - c[2]
        store[f"bag_{i}"] = {"case_origin": c.round(4).tolist(), "n_in_case_footprint": int(foot.sum()),
            "z_rel_case_bottom_below_0": int((z < 0.0).sum()), "z_rel_between_0_and_14mm": int(((z >= 0) & (z <= 0.01425)).sum()),
            "z_rel_above_14mm": int((z > 0.01425).sum()), "z_rel_min": float(z.min()) if len(z) else None, "z_rel_max": float(z.max()) if len(z) else None,
            "bag_min_z": float(P[:, 2].min())}
    (OUT / "bag_wrap.json").write_text(json.dumps(store, indent=1))
    return r
de.Scene.measure_all = patched
goal = json.loads(Path("doability/goal.json").read_text())
level1.run(bundle=Path("../egoinfinity__00be8c5b61e74e00a2a598187f1d63e3__isaac").resolve(), twin=Path(".").resolve(), out=OUT, seconds=2.0, goal=goal, render=False, sample_dt=0.05)
(OUT / "bag_wrap.json").write_text(json.dumps(store, indent=1)); print("PROBE", json.dumps(store))
