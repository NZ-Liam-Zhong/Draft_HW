#!/bin/bash
# E side (as rss), 2026-11-06 scale-up: wait for the pilot runner (PID) to finish its running jobs, then restart it
# as GPUs 0,1 x 2 (start_claude_e.sh, now --per-gpu 2). queue_claude_e.csv gets no new rows until then.
PID=$1; R=~/rss
log() { echo "$(date -u +%FT%TZ) $*"; }
log "waiting for pilot runner $PID's jobs"
while kill -0 $PID 2>/dev/null; do
  busy=0
  while IFS=, read -r s m; do [ "$s" = scene_id ] && continue; [ -n "$s" ] || continue
    [ -d $R/results/${s}__claude ] && [ ! -e $R/results/${s}__claude/status.json ] && busy=$((busy+1))
  done < $R/runner/queue_claude_e.csv
  [ $busy -eq 0 ] && break
  sleep 30
done
if kill -0 $PID 2>/dev/null; then
  pgrep -P $PID >/dev/null && { log "runner $PID still has children; waiting"; n=0; while pgrep -P $PID >/dev/null && [ $n -lt 40 ]; do sleep 15; n=$((n+1)); done; log "children: $(pgrep -P $PID | tr '\n' ' ')"; }
  kill $PID; sleep 5; kill -0 $PID 2>/dev/null && { sleep 20; kill -9 $PID 2>/dev/null; }
  log "stopped pilot runner $PID"
fi
cd $R/runner
nohup setsid bash $R/runner/start_claude_e.sh >> $R/runner/batch_claude_e.out 2>&1 < /dev/null &
sleep 5
log "started: $(pgrep -af '[r]unner.py --queue /home/rss/rss/runner/queue_claude_e.csv')"
