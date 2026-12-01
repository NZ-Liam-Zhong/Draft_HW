import shutil, subprocess
from pathlib import Path
SRC = Path.home() / "rss/isaac_doab"; DST = Path.home() / "rss/fixes/_exporter/doab_hist"
shutil.rmtree(DST, ignore_errors=True)
shutil.copytree(SRC, DST, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", ".stage"))
p = DST / "doab_eval.py"; s = p.read_text()
old = '''            d, _ = self._value("distance", {"a": args.get("part"), "b": args.get("region")})
'''
new = '''            # PROPOSAL 2026-11-12: the near test is its own distance check, at near_m. Measured with the outer
            # check's value in self._cur_value (GX011603's ram -0.0225 m <= SLAB_GAP_MAX_M), the distance switched
            # to slab-surface-gap mode and read the strip 0.222 m from the press slot it sat 2 mm from.
            saved = self._cur_value
            self._cur_value = float(args.get("near_m") or 0.0)
            try:
                d, _ = self._value("distance", {"a": args.get("part"), "b": args.get("region")})
            finally:
                self._cur_value = saved
'''
assert s.count(old) == 1
p.write_text(s.replace(old, new))
r = subprocess.run(["diff", "-u", str(SRC / "doab_eval.py"), str(p)], capture_output=True, text=True)
(DST.parent / "doab_eval_history_near.diff").write_text(r.stdout); print("ok")
