#!/bin/bash
# E side: once the restarted runner A (GPU 1 x 2, queue_claude_e.csv) runs, put back queue A job files hidden from the pilot runner.
until pgrep -f "[r]unner.py --queue /home/rss/rss/runner/queue_claude_e.csv --material  --gpus 1 --per-gpu 2" >/dev/null; do sleep 30; done
while IFS=, read -r s m; do [ "$s" = scene_id ] && continue
  f=~/rss/sources/$s/job.json.later; [ -e $f ] && [ ! -d ~/rss/results/${s}__claude ] && mv -n $f ~/rss/sources/$s/job.json && echo "$(date -u +%FT%TZ) restored $s"
done < ~/rss/runner/queue_claude_e.csv
