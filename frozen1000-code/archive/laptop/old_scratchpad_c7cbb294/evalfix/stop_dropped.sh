#!/bin/bash
# stop_dropped.sh (user, 2026-11-09): stop the builds of dropped scenes still running on D/C. Kills their agent and page
# processes every 10 s for 20 min (the runner restarts an agent up to 2 times and may start retry attempts); the runner
# then writes the failed result, which sweep_dropped.sh moves to results_dropped/ (kept, not deleted).
end=$(( $(date +%s) + 1200 ))
while [ $(date +%s) -lt $end ]; do
  for h in rss-d-u rss-c-u; do
    ssh -n -o BatchMode=yes $h 'while read s; do [ -d ~/rss/results/${s}__codex ] || continue; [ -f ~/rss/results/${s}__codex/status.json ] && continue; pids=$(pgrep -f "${s}__codex" | grep -v "^$$\$"); [ -n "$pids" ] && kill $pids 2>/dev/null && echo "$(date +%T) killed $(echo $pids | wc -w) proc of $s"; done < /home/rss/tmp/dropped_scenes.txt' 2>/dev/null | grep -v setlocale | sed "s/^/$h /"
  done
  sleep 10
done
echo "$(date +%T) stop_dropped done"
