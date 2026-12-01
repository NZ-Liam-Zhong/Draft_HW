#!/bin/bash
# Throughput restart on D: 5 -> 6 workers per GPU (15 -> 18 slots). No code change.
# 1. drain: feeder stopped, released-but-unstarted clips put back on hold (no new job starts)
# 2. wait until at most 2 batch jobs are in flight AND the retry runner (--retry-failed) has finished -- restart_d.sh
#    stops every page of an unfinished scene, which would include the retry runner's -- or 06:45 UTC at the latest
#    (then only if the retry runner is gone)
# 3. restart_d.sh 6 (runner, feeder, reaper), then check
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; LOG=$S/restart_tp.log
log() { echo "$(date -u +%T) $*" | tee -a $LOG; }
ssh -n -o BatchMode=yes rss-d-u 'P=$(pgrep -f "[f]eeder.py --round"); [ -n "$P" ] && kill $P; cd ~/rss/sources; n=0; for s in $(ls -d */job.json 2>/dev/null | cut -d/ -f1); do ls -d ~/rss/results/${s}__* >/dev/null 2>&1 && continue; mv $s/job.json $s/job.json.hold; n=$((n+1)); done; echo "feeder stopped; $n ready clips held"' 2>&1 | grep -v setlocale | tee -a $LOG
while true; do
  st=$(ssh -n -o BatchMode=yes rss-d-u 'cd ~/rss/results; n=0; for d in */; do x=${d%/}; [ -f $x/status.json ] && continue; [ -f $x/status.prev.json ] && continue; n=$((n+1)); done; echo "$n $(pgrep -fc "[r]unner.py --retry-failed")"' 2>/dev/null | grep -v setlocale | tail -1)
  read n rr <<< "$st"; log "drain: ${n:-?} batch jobs in flight, retry runner ${rr:-?}"
  [ -n "$n" ] && [ "$n" -le 2 ] && [ "${rr:-1}" = 0 ] && break
  [ "$(date -u +%H%M)" -ge 0645 ] && [ "$(date -u +%H%M)" -lt 1200 ] && [ "${rr:-1}" = 0 ] && { log "deadline reached"; break; }
  sleep 120
done
ssh -n -o BatchMode=yes rss-d-u 'bash ~/rss/runner/restart_d.sh 6' 2>&1 | grep -v setlocale | tee -a $LOG
sleep 150
ssh -n -o BatchMode=yes rss-d-u 'pgrep -fa "[r]unner.py --gpus|[f]eeder.py|[r]eap_pages" | cut -c1-90; grep -c "with codex" ~/rss/runner/logs/runner.log; pgrep -fc "[c]odex exec"' 2>&1 | grep -v setlocale | tee -a $LOG
log "RESTART_TP_DONE"
