import json, os, sys, time
from pathlib import Path
M = Path.home() / "rss/m34"; R = Path.home() / "rss"; ST = M / "orch2_state.json"
st = json.loads(ST.read_text())
# 1. undo the first deploy's discard of two already-staged results (legacy state rows without final_rev)
for sid in ("egoinfinity__1f6dace3620f43c8ad486ff72d380197", "egoinfinity__2ae0bd3f338344c886540242f1262e2b"):
    prev = sorted((R / "doab_level1").glob(f"{sid}.prev1794610196"))
    if prev and not (R / "doab_level1" / sid).exists():
        prev[0].rename(R / "doab_level1" / sid)
    S = st["s"][sid]; S["l1_rev"] = 0; S["final_rev"] = 0
# 2. re-run Level 1 (+ measure_start) on the current twin: defect scenes + the two staged mismatches
for sid in sys.argv[1:]:
    S = st["s"][sid]
    S["prestale"] = {k: S.get(k) for k in ("final", "final_rev", "staged_rev", "l1_rev")}
    S["l1_rev"] = -1; S["staged_rev"] = -1; S["final"] = None; S.pop("final_rev", None)
tmp = ST.with_suffix(".tmp"); tmp.write_text(json.dumps(st, indent=1)); os.replace(tmp, ST)
print("state reset", len(sys.argv) - 1)
