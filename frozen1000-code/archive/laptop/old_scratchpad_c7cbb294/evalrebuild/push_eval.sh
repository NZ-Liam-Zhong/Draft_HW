#!/bin/bash
# push_eval.sh <host> <ids file>: previous_attempts.md first, then the clip via push_sources.py (arrives as job.json.hold)
H=$1; IDS=$2; E=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/evalrebuild
SRC=/mnt/nas/Finished_Scenes/rss/_sources/egoinfinity
cd /home/test/rss_real2sim_pipeline/runner
while read -r s; do [ -n "$s" ] || continue
  ssh -n -o BatchMode=yes $H "mkdir -p ~/rss/sources/$s" 2>/dev/null &&
  rsync -a $SRC/$s/previous_attempts.md $H:rss/sources/$s/previous_attempts.md < /dev/null 2>/dev/null || { echo "$s brief FAILED"; continue; }
  python3 -u push_sources.py --queue ../queue/queue.csv --manifest /mnt/nas/00_READY/single_arm_workflows-2026-10-13/manifest.csv \
    --nas-root /mnt/nas --host $H --scratch /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/dispatchwork --only $s < /dev/null 2>&1 | grep -v setlocale | tail -1
done < $IDS
echo "push_eval $H done"
