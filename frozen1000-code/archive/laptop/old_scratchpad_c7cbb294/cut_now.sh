#!/bin/bash
# Cut the two runners now (with every process under them), requeue EM1-0649 clean, restart on the code on disk.
R=~/rss; PY=$R/robosimstudio/.venv/bin/python; RUN=$R/rss_real2sim_pipeline/runner
log() { echo "$(date -u +%FT%TZ) $*"; }
pkill -f "[d]rain_wait.sh"
tree() { for c in $(pgrep -P $1); do tree $c; done; echo $1; }
pids=""; for p in $(pgrep -f "[r]unner.py --gpus"); do pids="$pids $(tree $p)"; done
log "stopping runners and their processes: $(echo $pids | wc -w) pids"
kill -TERM $pids 2>/dev/null; sleep 15; kill -KILL $pids 2>/dev/null; sleep 2
# pages started with setsid are not children: kill any page of the two cut twins
for t in caryx__EM1-0649__codex openaoe__raw_019ff0a1-0191-4960-8e8d-29381038835a_seg_1__t0065__codex; do
  for p in $(pgrep -f "twins/$t/scene.py"); do kill -KILL $p; done; done
pgrep -f "[r]unner.py --gpus" >/dev/null && { log "a runner is still running, aborting"; exit 1; }
d=$R/results/caryx__EM1-0649__codex
for f in status.json status.prev.json; do [ -e $d/$f ] && mv $d/$f $d/${f%.json}.cut.json; done
log "EM1-0649 requeued (status files moved to *.cut.json)"
for j in $R/sources/*/job.json.rhold; do [ -e "$j" ] && mv "$j" "${j%.rhold}"; done
cd $RUN
setsid nohup $PY -u runner.py --gpus 0,1 --per-gpu 4 --agents codex --material "" >> $R/runner/batch.out 2>&1 < /dev/null &
sleep 10
setsid nohup $PY -u feeder.py --round 1 --material rigid,granular,flexible --weights 2,1,1 --ready 4 >> $R/runner/feeder.out 2>&1 < /dev/null &
sleep 30
setsid nohup $PY -u runner.py --gpus 0,1 --per-gpu 1 --port-base 8200 --retry-failed all >> $R/runner/retry_old.out 2>&1 < /dev/null &
log "restarted: queue runner 4 per GPU, feeder ready=4, retry runner 1 per GPU"
