#!/usr/bin/env python3
"""one line per repeat + majority for a bag_job work dir (l2op bag spike)."""
import json, sys
from pathlib import Path
W = Path(sys.argv[1])
rows = []
try:   # FILM_IN_RIGID is reported for the TESTED bag only; other deformables (neighbour bags) are listed as 'other'
    SP = json.loads((W / "spec.json").read_text()); BAGK = {SP.get("bag"), SP.get("bag_prim")} - {None}
except Exception:  # noqa: BLE001
    BAGK = set()
def tested(x):
    t = json.dumps(x)
    return (not BAGK) or any(k in t for k in BAGK)
for d in sorted(W.glob("r*/")):
    j = d / "bag_test.json"
    if not j.exists():
        print(f"{d.name}: NO bag_test.json (crash/timeout; see level2_{d.name}.log)"); continue
    r = json.loads(j.read_text())
    pre = d / "precheck.json"; fir = None
    if pre.exists():
        try:
            pj = json.loads(pre.read_text()); items = pj.get("items") or pj.get("results") or []
            fir = [x for x in items if isinstance(x, dict) and str(x.get("kind", "")).startswith("FILM_IN_RIGID")]
            oth = [x for x in fir if not tested(x)]; fir = [x for x in fir if tested(x)]
            fir = [(x.get("status"), x.get("kind"), x.get("n_points"), str(x.get("item"))[:80]) for x in fir] + \
                  ([f"other deformables: {len(oth)}"] if oth else [])
        except Exception as e:  # noqa: BLE001
            fir = f"unreadable {e}"
    print(f"{d.name}: {r.get('verdict_line') or 'ERROR ' + str(r.get('error'))} | FILM_IN_RIGID {fir} | pins_release_effective {r.get('release_effective')} | wall {r.get('wall_s')} s")
    rows.append(r)
