#!/bin/bash
# release_priority.sh: release (job.json.hold -> job.json) the 35 new eval rebuilds and 2 sim-vs-real clips as feed35
# pushes them, so they are ready ahead of normal intake. Ends when all 37 are released or started.
while true; do
  left=0
  for h in rss-d-u rss-c-u; do
    n=$(ssh -n -o BatchMode=yes $h 'cd ~/rss; l=0; while read s; do if [ -f sources/$s/job.json.hold ] && ! ls -d results/${s}__* >/dev/null 2>&1; then mv sources/$s/job.json.hold sources/$s/job.json && echo "released $s" >&2; elif [ ! -f sources/$s/job.json ] && ! ls -d results/${s}__* >/dev/null 2>&1; then l=$((l+1)); fi; done < /home/rss/tmp/priority.txt; echo $l' 2>>/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/evalfix/release_priority.log | grep -v setlocale | tail -1)
    left=$((left + ${n:-1}))
  done
  [ "$left" -eq 0 ] && { echo "$(date +%T) all released or started" >> /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/evalfix/release_priority.log; exit 0; }
  sleep 120
done
