#!/bin/bash
# queue + upload one chunk of cut segments: $1 = chunk number
set -e
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; N="/run/user/1001/gvfs/smb-share:server=10.0.0.47,share=data"
PY=/home/test/robosimstudio/.venv/bin/python; M="$N/00_READY/single_arm_workflows-2026-10-13/manifest.csv"
cd /home/test/rss_real2sim_pipeline/queue
$PY -u cut_segments.py --segments $S/segments_chunk$1.json --nas-root "$N" --out-rel Finished_Scenes/rss/_sources/segments \
  --queue queue.csv --manifest "$M" --scratch $S/cutwork --workers 1 | tail -1
scp -q queue.csv scene-creation:rss/rss_real2sim_pipeline/queue/queue.csv
$PY -u ../runner/push_sources.py --queue queue.csv --manifest "$M" --nas-root "$N" --host scene-creation \
  --scratch $S/cutwork --only "$(cat $S/chunk$1_ids.txt)" > push_chunk$1.log 2>&1
echo "chunk $1 pushed: $(grep -c '"status": "ok"' push_chunk$1.log) ok, $(grep -c '"status": "error"' push_chunk$1.log) errors"
