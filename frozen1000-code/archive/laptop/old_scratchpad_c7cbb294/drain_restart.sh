#!/bin/bash
# Drain the runner (no new clips), wait for the scenes in progress to finish, restart it with more slots.
#   drain_restart.sh <per_gpu>
PER_GPU=${1:-4}
R=~/rss; PY=$R/robosimstudio/.venv/bin/python; RUN=$R/rss_real2sim_pipeline/runner
log() { echo "$(date -u +%FT%TZ) $*"; }
pkill -f "rss_real2sim_pipeline/runner/[f]eeder.py" ; pkill -f "[f]eeder.py --hold-all"; sleep 2
pgrep -f "[f]eeder.py" >/dev/null && { log "feeder still running, aborting"; exit 1; }
log "feeder stopped"
# put back any clip released to the runner but not started yet
n=0; for j in $R/sources/*/job.json; do [ -e "$j" ] || continue; s=$(basename $(dirname $j))
  ls -d $R/results/${s}__* >/dev/null 2>&1 || { mv "$j" "$j.hold"; n=$((n+1)); }; done
log "held $n released-but-unstarted clips"
while :; do
  busy=0; for d in $R/results/*/; do [ -f $d/status.json ] || busy=$((busy+1)); done
  [ $busy -eq 0 ] && break
  sleep 30
done
log "all scenes in progress have finished"
pkill -f "[r]unner.py --gpus" ; sleep 5
pgrep -f "[r]unner.py --gpus" >/dev/null && { log "runner still running, aborting"; exit 1; }
cd $RUN
setsid nohup $PY -u runner.py --gpus 0,1 --per-gpu $PER_GPU --agents codex --material "" >> $R/runner/batch.out 2>&1 < /dev/null &
sleep 10
setsid nohup $PY -u feeder.py --round 1 --material rigid,granular,flexible --weights 2,1,1 --ready $PER_GPU >> $R/runner/feeder.out 2>&1 < /dev/null &
log "restarted: runner with $PER_GPU per GPU, feeder ready=$PER_GPU"
