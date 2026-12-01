#!/bin/bash
# sweep_dropped.sh: builds of dropped scenes that were already running on D/C when they were dropped (2026-11-09):
# as each finishes, move its result to results_dropped/ before the puller (5-min cycle) can copy it. Ends when none run.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
while true; do
  left=0
  for h in rss-d-u rss-c-u; do
    out=$(ssh -n -o BatchMode=yes $h 'cd ~/rss; mkdir -p results_dropped; b=0; while read s; do d=results/${s}__codex; [ -d $d ] || continue; if [ -f $d/status.json ]; then mv $d results_dropped/${s}__codex.after_drop_$(date +%H%M%S) && echo "moved $s"; else b=$((b+1)); fi; done < /home/rss/tmp/dropped_scenes.txt; echo "running $b"' 2>/dev/null | grep -v setlocale)
    echo "$out" | grep moved | sed "s/^/$(date +%T) $h /"
    n=$(echo "$out" | awk '/^running/{print $2}'); left=$((left + ${n:-1}))
  done
  [ "$left" -eq 0 ] && { echo "$(date +%T) none running; done"; exit 0; }
  sleep 20
done
