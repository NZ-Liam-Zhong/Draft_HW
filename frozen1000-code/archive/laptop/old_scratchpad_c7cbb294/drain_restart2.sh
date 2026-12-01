#!/bin/bash
# drain_restart2.sh (D, as rss; 2026-11-06): drain (no new clips; scenes in progress finish, at most 75 min),
# then restart with the remote-export (C's exportd) and content-filter patches already applied to runner.py.
R=~/rss; RUN=$R/rss_real2sim_pipeline/runner; log() { echo "$(date -u +%FT%TZ) $*"; }
pkill -f "[f]eeder.py --round"; sleep 2
pgrep -f "[f]eeder.py --round" >/dev/null && { log "feeder still running, aborting"; exit 1; }
n=0; for j in $R/sources/*/job.json; do [ -e "$j" ] || continue; s=$(basename $(dirname $j))
  ls -d $R/results/${s}__* >/dev/null 2>&1 || { mv "$j" "$j.hold"; n=$((n+1)); }; done
log "feeder stopped; held $n released-but-unstarted clips"
end=$(( $(date +%s) + 75*60 ))
while [ $(date +%s) -lt $end ]; do
  busy=0; for d in $R/results/*__codex/; do [ -f $d/status.json ] || busy=$((busy+1)); done
  [ $busy -eq 0 ] && break
  sleep 30
done
log "drain over ($busy still in progress)"
bash $R/runner/restart_d.sh 2
