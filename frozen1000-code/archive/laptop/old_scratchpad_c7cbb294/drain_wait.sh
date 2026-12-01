#!/bin/bash
# Second half of drain_both.sh: holds are already in place. Wait until no runner has a job in flight (every results
# dir has status.json and neither runner has child processes, 3 checks 20 s apart), then restart both + the feeder.
R=~/rss; PY=$R/robosimstudio/.venv/bin/python; RUN=$R/rss_real2sim_pipeline/runner
log() { echo "$(date -u +%FT%TZ) $*"; }
quiet=0
while [ $quiet -lt 3 ]; do
  busy=0; for d in $R/results/*/; do [ -f $d/status.json ] || busy=$((busy+1)); done
  for p in $(pgrep -f "[r]unner.py --gpus"); do pgrep -P $p >/dev/null && busy=$((busy+1)); done
  [ $busy -eq 0 ] && quiet=$((quiet+1)) || quiet=0
  sleep 20
done
log "all scenes in progress have finished"
pkill -f "[r]unner.py --gpus"; sleep 5
pgrep -f "[r]unner.py --gpus" >/dev/null && { log "a runner is still running, aborting"; exit 1; }
for j in $R/sources/*/job.json.rhold; do [ -e "$j" ] && mv "$j" "${j%.rhold}"; done
cd $RUN
setsid nohup $PY -u runner.py --gpus 0,1 --per-gpu 4 --agents codex --material "" >> $R/runner/batch.out 2>&1 < /dev/null &
sleep 10
setsid nohup $PY -u feeder.py --round 1 --material rigid,granular,flexible --weights 2,1,1 --ready 4 >> $R/runner/feeder.out 2>&1 < /dev/null &
sleep 30
setsid nohup $PY -u runner.py --gpus 0,1 --per-gpu 1 --port-base 8200 --retry-failed all >> $R/runner/retry_old.out 2>&1 < /dev/null &
log "restarted: queue runner 4 per GPU, feeder ready=4, retry runner 1 per GPU"
