#!/bin/bash
# Restart only the queue runner (the retry runner keeps going) on the code on disk, once EM1-0649's repair has its
# result (or by 19:40 at the latest). Cuts EM1-0307 (plate pick-place; the user wants no more) and holds it.
R=~/rss; PY=$R/robosimstudio/.venv/bin/python; RUN=$R/rss_real2sim_pipeline/runner
log() { echo "$(date -u +%FT%TZ) $*"; }
until grep "caryx__EM1-0649__codex" $R/runner/batch.out | awk '$1 > "2026-11-02T18:59"' | grep -qE "finished early|hit the time cap|failed|kept attempt" \
      || [ "$(date -u +%H%M)" -ge 1940 ]; do sleep 30; done
log "EM1-0649: $(grep caryx__EM1-0649__codex $R/runner/batch.out | tail -1 | cut -c27-140)"
q=$(pgrep -f "[r]unner.py --gpus 0,1 --per-gpu 4")
[ -z "$q" ] && { log "no queue runner"; exit 1; }
tree() { for c in $(pgrep -P $1); do tree $c; done; echo $1; }
pids=$(tree $q); log "stopping queue runner $q and $(echo $pids | wc -w) processes"
kill -TERM $pids 2>/dev/null; sleep 15; kill -KILL $pids 2>/dev/null; sleep 2
# pages started with setsid are not its children: stop pages of twins with no status.json that the retry runner isn't on
for p in $(pgrep -f "real2sim_agent.serve"); do
  n=$(tr "\0" " " < /proc/$p/cmdline | grep -o "\-\-scene \S*" | sed "s#.*/twins/##; s#/.*##")
  [ -z "$n" ] && continue
  [ -f $R/results/$n/status.json ] || [ -f $R/results/$n/status.prev.json ] && continue
  kill -9 $p; log "stopped page $p ($n)"; done
for s in caryx__EM1-0307; do [ -e $R/sources/$s/job.json ] && mv $R/sources/$s/job.json $R/sources/$s/job.json.hold && log "held $s (plate)"; done
cd $RUN
setsid nohup $PY -u runner.py --gpus 0,1 --per-gpu 4 --agents codex --material "" >> $R/runner/batch.out 2>&1 < /dev/null &
sleep 10
setsid nohup $PY -u feeder.py --round 1 --material rigid,granular,flexible --weights 2,1,1 --ready 4 >> $R/runner/feeder.out 2>&1 < /dev/null &
log "restarted queue runner (re-reads queue.csv) and feeder on round 1 (new tasks)"
