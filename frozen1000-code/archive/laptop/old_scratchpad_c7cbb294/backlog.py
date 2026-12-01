import csv, collections
from pathlib import Path
R = Path.home() / "rss"; S, RES = R / "sources", R / "results"
rows = list(csv.DictReader(open(R / "rss_real2sim_pipeline/queue/queue.csv")))
c = collections.Counter()
for r in rows:
    sid = r["scene_id"]; rd = int(r["diversity_round"]); plate = rd >= 1000
    grp = ("plate " if plate else "") + ("first-of-task" if rd in (1, 1001) else "near-duplicate")
    st = "done/running" if any(RES.glob(f"{sid}__*")) else "held on host" if (S/sid/"job.json.hold").exists() \
        else "released" if (S/sid/"job.json").exists() else "not uploaded"
    c[(grp, st)] += 1
for k in sorted(c): print(f"{k[0]:28s} {k[1]:14s} {c[k]}")
print("total rows", len(rows))
