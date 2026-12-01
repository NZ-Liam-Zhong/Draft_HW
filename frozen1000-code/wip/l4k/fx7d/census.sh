#!/bin/bash
# census.sh: pull every to_gcp/doability manifest + L1 agent goal, then usda of volume scenes; writes census/*.
cd ~/rss/fx7d; mkdir -p census/man census/goal census/usda
B=gs://rss-frozen1000-sync
gsutil -m -q rsync -r -x '(?!.*isaac/manifest\.json$).*' $B/to_gcp/doability census/man > census/rsync_man.log 2>&1
gsutil -m -q rsync -r -x '(?!.*doability/goal\.json$).*' $B/from_gcp/doability_level1 census/goal > census/rsync_goal.log 2>&1
python3 - <<'PY'
import json, glob, os
vol = []
for f in glob.glob("census/man/*/isaac/manifest.json"):
    sid = f.split("/")[2]
    try:
        m = json.load(open(f))
    except Exception:
        continue
    if int((m.get("counts") or {}).get("tetrahedra", 0) or 0) > 0:
        vol.append(sid)
open("census/vol_sids.txt", "w").write("\n".join(sorted(vol)) + "\n")
print("volume scenes", len(vol))
PY
while read sid; do
  [ -f census/usda/$sid.usda ] || gsutil -q cp $B/to_gcp/doability/$sid/isaac/scene.usda census/usda/$sid.usda
done < census/vol_sids.txt
echo CENSUS_PULLED
