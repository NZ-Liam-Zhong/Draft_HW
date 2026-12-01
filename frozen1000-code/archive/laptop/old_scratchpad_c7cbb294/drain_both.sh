#!/bin/bash
# Drain both runners (the queue and the retry of old failures), let every scene in progress finish, restart both
# on the code on disk. No job is cut short: new starts are held, running ones end on their own.
R=~/rss; PY=$R/robosimstudio/.venv/bin/python; RUN=$R/rss_real2sim_pipeline/runner
log() { echo "$(date -u +%FT%TZ) $*"; }
pkill -f "[f]eeder.py --round"; pkill -f "[f]eeder.py --hold-all"; sleep 2
pgrep -f "[f]eeder.py --" >/dev/null && { log "feeder still running, aborting"; exit 1; }
log "feeder stopped"
# queue: clips released to the runner but not started
n=0; for j in $R/sources/*/job.json; do [ -e "$j" ] || continue; s=$(basename $(dirname $j))
  ls -d $R/results/${s}__* >/dev/null 2>&1 || { mv "$j" "$j.hold"; n=$((n+1)); }; done
log "held $n released-but-unstarted clips"
# retry runner: the failed twins it has not started (it only takes one whose job.json is there)
m=0; for s in $($PY - <<'P'
import json, glob, os
for st in glob.glob(os.path.expanduser("~/rss/results/*/status.json")):
    s = json.load(open(st)); i = s.get("isaac") or {}
    if len(s.get("attempts") or []) > 1: continue
    if i.get("isaac_check_ok") is False or i.get("grain_check_ok") is False: print(s["scene_id"])
P
); do j=$R/sources/$s/job.json; [ -e "$j" ] && { mv "$j" "$j.rhold"; m=$((m+1)); }; done
log "held $m old failures not yet retried"
while :; do
  busy=0; for d in $R/results/*/; do [ -f $d/status.json ] || busy=$((busy+1)); done
  [ $busy -eq 0 ] && break
  sleep 30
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
