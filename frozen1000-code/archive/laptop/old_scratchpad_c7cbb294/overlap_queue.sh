#!/bin/bash
# Start a new queue runner (code on disk) beside the old one; the old one only finishes the jobs it has (the new rows
# are not in its job list). Stop it once it has had no child processes for 3 checks 2 min apart.
# $1 = per-gpu, $2 = port base for the new runner
R=~/rss; PY=$R/robosimstudio/.venv/bin/python; RUN=$R/rss_real2sim_pipeline/runner
log() { echo "$(date -u +%FT%TZ) $*"; }
export NVM_DIR=$HOME/.nvm; . $NVM_DIR/nvm.sh >/dev/null 2>&1
old=$(pgrep -f "[r]unner.py --gpus 0,1 --per-gpu $1 --agents codex")
log "old queue runner(s): $old"
cd $RUN; setsid nohup $PY -u runner.py --gpus 0,1 --per-gpu $1 --agents codex --material "" --port-base $2 >> $R/runner/batch.out 2>&1 < /dev/null &
log "new queue runner $! on ports $2+"
for o in $old; do
  quiet=0; while [ $quiet -lt 3 ]; do pgrep -P $o >/dev/null && quiet=0 || quiet=$((quiet+1)); sleep 120; done
  kill $o; sleep 5; kill -9 $o 2>/dev/null; log "stopped old queue runner $o (its jobs finished)"
done
