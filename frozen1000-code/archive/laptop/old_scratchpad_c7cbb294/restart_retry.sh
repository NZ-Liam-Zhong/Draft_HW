#!/bin/bash
# Restart only the retry runner on the code on disk: hold the old failures it has not started, let its current jobs
# finish (no children for 3 checks 20 s apart), stop it, release the held ones, start it again.
R=~/rss; PY=$R/robosimstudio/.venv/bin/python; RUN=$R/rss_real2sim_pipeline/runner
log() { echo "$(date -u +%FT%TZ) $*"; }
r=$(pgrep -f "[r]etry-failed all"); [ -z "$r" ] && { log "no retry runner"; exit 1; }
m=0; for s in $($PY - <<'P'
import json, glob, os
for st in glob.glob(os.path.expanduser("~/rss/results/*/status.json")):
    s = json.load(open(st)); i = s.get("isaac") or {}
    if len(s.get("attempts") or []) > 1: continue
    if i.get("isaac_check_ok") is False or i.get("grain_check_ok") is False: print(s["scene_id"])
P
); do j=$R/sources/$s/job.json; [ -e "$j" ] && { mv "$j" "$j.rhold"; m=$((m+1)); }; done
log "held $m old failures not yet retried; waiting for retry runner $r to finish its current jobs"
quiet=0; while [ $quiet -lt 3 ]; do pgrep -P $r >/dev/null && quiet=0 || quiet=$((quiet+1)); sleep 20; done
kill $r; sleep 5; kill -9 $r 2>/dev/null
for j in $R/sources/*/job.json.rhold; do [ -e "$j" ] && mv "$j" "${j%.rhold}"; done
cd $RUN; setsid nohup $PY -u runner.py --gpus 0,1 --per-gpu 1 --port-base 8200 --retry-failed all >> $R/runner/retry_old.out 2>&1 < /dev/null &
log "retry runner restarted on the new code"
