#!/bin/bash
# t1fix (2026-11-07): an eval clip restarted at 00:42 UTC with the OLD soft-all brief in its prompt. The runner pops a
# taken job from its pending list, so a stopped job is never rebuilt until the runner restarts. This waits for the job's
# status.json, then moves results/<name>, its twin and runner logs to ~/rss/results_rerun_old/<name>.<ts>/ so the next
# runner restart rebuilds it from scratch (sources/<id>/previous_attempts.md is already the corrected brief).
# Nothing is deleted.   setsid nohup bash rerun_after_finish.sh <name> >> ~/rss/results_rerun_old/t1fix.log 2>&1 &
N=$1; R=~/rss; RES=$R/results/$N; TW=$R/robosimstudio/examples/live/twins/$N; LG=$R/runner/logs/$N
log() { echo "$(date -u +%FT%TZ) $N: $*"; }
log "waiting for status.json"
while [ ! -f $RES/status.json ]; do sleep 5; done
sleep 3
pgrep -f "[r]eal2sim_agent.serve --port [0-9]* --scene $TW/" >/dev/null && { sleep 30; }
D=$R/results_rerun_old/$N.$(date -u +%Y%m%dT%H%M%SZ); mkdir -p $D
mv $RES $D/results && log "moved results -> $D/results"
[ -d $TW ] && mv $TW $D/twin && log "moved twin -> $D/twin"
[ -d $LG ] && mv $LG $D/logs && log "moved logs -> $D/logs"
log "done; rebuilt at the next runner restart"
