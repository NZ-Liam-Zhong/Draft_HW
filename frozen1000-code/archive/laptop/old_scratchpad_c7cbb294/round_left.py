import csv, collections, os
from pathlib import Path
R = Path.home() / "rss"; S, RES = R / "sources", R / "results"
rows = list(csv.DictReader(open(R / "rss_real2sim_pipeline/queue/queue.csv")))
c = collections.Counter()
for r in rows:
    sid = r["scene_id"]; started = any(RES.glob(f"{sid}__*"))
    st = "started" if started else "held" if (S/sid/"job.json.hold").exists() else "ready" if (S/sid/"job.json").exists() else "no_source"
    c[(r.get("diversity_round"), r.get("material"), st)] += 1
for k in sorted(c, key=str): print(k, c[k])
