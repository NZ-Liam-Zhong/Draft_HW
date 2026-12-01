#!/bin/bash
# Start the new queue runner + feeder now beside the old queue runner, which only finishes EM1-0649; stop the old one
# once EM1-0649 has its final result.
R=~/rss; PY=$R/robosimstudio/.venv/bin/python; RUN=$R/rss_real2sim_pipeline/runner
log() { echo "$(date -u +%FT%TZ) $*"; }
pkill -f "[r]estart_queue.sh"
old=$(pgrep -f "[r]unner.py --gpus 0,1 --per-gpu 4 --agents codex --material $")
[ -z "$old" ] && old=$(pgrep -f "[r]unner.py --gpus 0,1 --per-gpu 4")
log "old queue runner: $old"
j=$R/sources/caryx__EM1-0649/job.json; [ -e $j ] && mv $j $j.ohold && log "held EM1-0649 job.json for the new runner"
cd $RUN
setsid nohup $PY -u runner.py --gpus 0,1 --per-gpu 4 --agents codex --material "" --port-base 8300 >> $R/runner/batch.out 2>&1 < /dev/null &
new=$!; sleep 10
setsid nohup $PY -u feeder.py --round 1 --material rigid,granular,flexible --weights 2,1,1 --ready 4 >> $R/runner/feeder.out 2>&1 < /dev/null &
log "started new queue runner $new (ports 8300+) and feeder round 1"
until grep "caryx__EM1-0649__codex" $R/runner/batch.out | awk '$1 > "2026-11-02T19:00"' | grep -qE "finished early|hit the time cap|kept attempt|failed in|did not"; do
  pgrep -P $old >/dev/null || { sleep 60; pgrep -P $old >/dev/null || break; }; sleep 30; done
log "EM1-0649: $(grep caryx__EM1-0649__codex $R/runner/batch.out | tail -1 | cut -c27-160)"
sleep 20
if [ -f $R/results/caryx__EM1-0649__codex/status.json ] || ! pgrep -P $old >/dev/null; then
  kill $old; sleep 5; kill -9 $old 2>/dev/null; log "stopped old queue runner $old"
  [ -e $j.ohold ] && [ ! -f $R/results/caryx__EM1-0649__codex/status.json ] && mv $j.ohold $j && log "EM1-0649 had no result: released for the new runner"
else log "old runner still busy on EM1-0649 (a retry started): left running"; fi
