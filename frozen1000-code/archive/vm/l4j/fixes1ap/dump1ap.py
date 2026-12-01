"""fixer1ap: dump1ap.py OUT.npz NAMES(comma) <level1 args...>: level1.main unchanged; diagnostics only.
Wraps doab_eval.Scene.measure_all to record Scene.points(name) for NAMES at the first and last measurement."""
import sys, numpy as np
from pathlib import Path
sys.path.insert(0, str(Path.home() / "rss/isaac_doab"))
outp, names = sys.argv[1], sys.argv[2].split(","); argv = sys.argv[3:]
import level1 as L1
import doab_eval as de
REC = {}
_orig = de.Scene.measure_all
def wrapped(self, checks, *a, **k):
    r = _orig(self, checks, *a, **k)
    tag = "first" if "first" not in {t.split(":")[0] for t in REC} else "last"
    for n in names:
        try:
            P = self.points(n, full=True)
            P = P[0] if isinstance(P, tuple) else P
            REC[f"{tag}:{n}"] = np.asarray(P, float)
        except Exception as e:
            REC[f"{tag}:{n}:err"] = np.array([str(e)])
    np.savez(outp, **REC)
    return r
de.Scene.measure_all = wrapped
L1.main(argv)
