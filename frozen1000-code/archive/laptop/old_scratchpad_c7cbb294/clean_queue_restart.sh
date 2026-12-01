#!/bin/bash
# Stop every queue runner (not the retry runner) with all its processes and the pages of scenes in progress that are
# not the retry runner's, then start ONE queue runner. $1 = per-gpu
R=~/rss; PY=$R/robosimstudio/.venv/bin/python; RUN=$R/rss_real2sim_pipeline/runner
log() { echo "$(date -u +%FT%TZ) $*"; }
export NVM_DIR=$HOME/.nvm; . $NVM_DIR/nvm.sh >/dev/null 2>&1
pkill -f "[o]verlap_queue.sh"
tree() { for c in $(pgrep -P $1); do tree $c; done; echo $1; }
pids=""; for q in $(pgrep -f "[r]unner.py --gpus 0,1 --per-gpu $1 --agents codex"); do pids="$pids $(tree $q)"; done
log "stopping queue runners and $(echo $pids | wc -w) processes"
kill -TERM $pids 2>/dev/null; sleep 15; kill -KILL $pids 2>/dev/null; sleep 2
for p in $(pgrep -f "real2sim_agent.serve"); do
  n=$(tr "\0" " " < /proc/$p/cmdline 2>/dev/null | grep -o "\-\-scene \S*" | sed "s#.*/twins/##; s#/.*##")
  [ -z "$n" ] && continue
  { [ -f $R/results/$n/status.json ] || [ -f $R/results/$n/status.prev.json ]; } && continue
  kill -9 $p; log "stopped page $p ($n)"; done
pgrep -f "[r]unner.py --gpus 0,1 --per-gpu $1 --agents codex" && { log "a queue runner survived; aborting"; exit 1; }
cd $RUN; setsid nohup $PY -u runner.py --gpus 0,1 --per-gpu $1 --agents codex --material "" >> $R/runner/batch.out 2>&1 < /dev/null &
log "started one queue runner $! ($1 per GPU)"
