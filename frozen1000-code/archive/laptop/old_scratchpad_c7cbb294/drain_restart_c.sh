#!/bin/bash
# C creation pilot (as rss on C; 2026-11-06): drain (no new clips; the scenes in progress finish, at most 75 min), then
# restart the pilot's runner + feeder from start_c.sh so it picks up the per-scene time budget. Touches nothing else on C.
R=~/rss; log() { echo "$(date -u +%FT%TZ) $*"; }
F=$(pgrep -f "[f]eeder.py --round 1 --material rigid,granular,flexible --weights 2,1,1 --ready 2"); [ -n "$F" ] && kill $F; sleep 2
n=0; for j in $R/sources/*/job.json; do [ -e "$j" ] || continue; s=$(basename $(dirname $j))
  ls -d $R/results/${s}__* >/dev/null 2>&1 || { mv "$j" "$j.hold"; n=$((n+1)); }; done
log "C feeder stopped; held $n released-but-unstarted clips"
end=$(( $(date +%s) + 75*60 ))
while [ $(date +%s) -lt $end ]; do
  busy=0; for d in $R/results/*__codex/; do [ -f $d/status.json ] || busy=$((busy+1)); done
  [ $busy -eq 0 ] && break; sleep 30
done
log "drain over ($busy still in progress)"
tree() { for c in $(pgrep -P $1); do tree $c; done; echo $1; }
P=$(pgrep -f "[r]unner.py --gpus 0,1 --per-gpu 1 --agents codex"); pids=""; for q in $P; do pids="$pids $(tree $q)"; done
log "stopping pilot runner ($(echo $pids | wc -w) processes)"; kill -TERM $pids 2>/dev/null; sleep 12; kill -KILL $pids 2>/dev/null
for p in $(pgrep -f "real2sim_agent.serve --port 810[0-9] "); do
  n=$(tr "\0" " " < /proc/$p/cmdline 2>/dev/null | grep -o "\-\-scene \S*" | sed "s#.*/twins/##; s#/.*##")
  [ -n "$n" ] && [ ! -f $R/results/$n/status.json ] && kill -9 $p && log "stopped page $p ($n)"
done
bash $R/runner/start_c.sh
