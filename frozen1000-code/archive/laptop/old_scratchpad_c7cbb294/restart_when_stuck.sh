#!/bin/bash
# Restart the queue runner (code on disk) only once it has had no child processes for 3 checks 2 min apart: its
# in-flight jobs are done (a deadlocked runner lets each job run to its next log line, after status.json). $1 = per-gpu
R=~/rss; log() { echo "$(date -u +%FT%TZ) $*"; }
q=$(pgrep -f "[r]unner.py --gpus 0,1 --per-gpu $1 --agents codex"); log "watching queue runner $q"
quiet=0; while [ $quiet -lt 3 ]; do pgrep -P $q >/dev/null && quiet=0 || quiet=$((quiet+1)); sleep 120; done
log "runner $q idle 6 min: restarting"
bash $R/runner/clean_queue_restart.sh $1
