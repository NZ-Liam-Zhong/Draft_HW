#!/bin/bash
# laptop: (1) append new HUMAN_REVIEW rows queued by the l4k orchestrator to ~/Desktop/frozen1000_HUMAN_REVIEW.csv
# (dedupe on scene_id+category); (2) user decision 2026-11-13 on band scenes: when a band scene is staged (the
# orchestrator stages a band scene only on Level 1 GOAL VALID with its encircles check present), mark its open row
# "decided (user 2026-11-13): (a) accept edge loop + encircles".
cd /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/m34
while true; do
  timeout 60 gcloud compute ssh rss-fix-l4k --project domino-514406 --zone asia-southeast1-c --command 'cat ~/rss/m34/human_review_pending.jsonl 2>/dev/null' > review_pending.jsonl.tmp 2>/dev/null && mv review_pending.jsonl.tmp review_pending.jsonl
  timeout 60 gsutil -q cp gs://rss-frozen1000-sync/from_gcp/m34/heartbeat_rss-fix-l4k.json heartbeat_l4k.json 2>/dev/null
  python3 - <<'PY'
import csv, json, fcntl, os
from pathlib import Path
out = Path.home() / "Desktop/frozen1000_HUMAN_REVIEW.csv"
_lk = open(Path.home() / "Desktop/.frozen1000_HUMAN_REVIEW.csv.lock", "w"); fcntl.flock(_lk, fcntl.LOCK_EX)
F = ["added_utc", "scene_id", "category", "question", "options", "recommendation", "agent", "status"]
rows = list(csv.DictReader(open(out))) if out.exists() else []
have = {(r["scene_id"], r["category"]) for r in rows}
changed = 0
for l in open("review_pending.jsonl"):
    try:
        r = json.loads(l)
    except Exception:
        continue
    if (r["scene_id"], r["category"]) not in have:
        rows.append({k: r.get(k, "") for k in F}); have.add((r["scene_id"], r["category"])); changed += 1
BANDS = ("8752272df3db47fc9b4b738500f72b23", "c35b01e8d80b444fa1a8d42e91d0de18", "347354e9644a4dc1b9c3da23c5a4ba88",
         "d0f2729536564397b44cf4f5f9d7b982")
DEC = "decided (user 2026-11-13): (a) accept edge loop + encircles"
try:
    hb = json.load(open("heartbeat_l4k.json"))["scenes"]
except Exception:
    hb = {}
for b in BANDS:
    st = (hb.get("egoinfinity__" + b) or {}).get("stage", "")
    if st.startswith("final: staged"):
        for r in rows:
            if b in r["scene_id"] and r["status"] != DEC and not r["status"].startswith("decided (user 2026-11-13)") \
                    and any(w in (r["category"] + r["question"]).lower() for w in ("band", "mechanism not modelled", "encircl")):
                r["status"] = DEC; changed += 1
if changed:
    tmp = str(out) + ".tmp_sync"
    with open(tmp, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=F, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
    os.replace(tmp, out)
    print(changed, "changes")
PY
  sleep 600
done
