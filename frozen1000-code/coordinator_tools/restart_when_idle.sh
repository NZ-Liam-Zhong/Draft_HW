#!/bin/bash
# restart_when_idle.sh (runs ON a pool VM, nohup) -- one-shot: restart the pool_runner loop at the first moment it has
# NO running pool jobs and is sleeping between passes (so no claim is in flight), to pick up a new pool_runner.sh.
# Loop PID = holder of runner2.flock (jobs and the sleep close fd 9). Kills only that PID and its `sleep` child, never jobs.
# Gives up after 72 h. Does nothing if the loop isn't running (STOP file / not installed). Log: ~/rss/pool_runner/runner.log
R=~/rss/pool_runner; LOG=$R/runner.log; end=$(( $(date +%s) + 259200 ))
log(){ echo "$(date -u +%FT%TZ) restart_when_idle: $*" >> $LOG; }
exec 7> $R/restart_when_idle.flock; flock -n 7 || exit 0
want=$(md5sum < $R/pool_runner.sh | cut -c1-32); log "armed (target pool_runner.sh md5 $want)"
while [ $(date +%s) -lt $end ]; do
  L=$(fuser $R/runner2.flock 2>/dev/null | tr -s ' ' '\n' | grep -E '^[0-9]+$' | head -1)
  [ -n "$L" ] || { log "no loop running: nothing to restart; exit"; exit 0; }
  n=0; for f in $R/run/*.pid; do [ -e "$f" ] && kill -0 "$(cat $f)" 2>/dev/null && n=$((n+1)); done
  sp=$(pgrep -P $L -x sleep | head -1)
  if [ $n = 0 ] && [ -n "$sp" ]; then
    kill $L; sleep 1; kill $sp 2>/dev/null; sleep 2
    kill -0 $L 2>/dev/null && { log "loop $L still alive after TERM; retry"; continue; }
    setsid nohup bash $R/pool_runner.sh loop >> $R/nohup.log 2>&1 < /dev/null 7>&- &
    log "restarted idle loop (old pid $L) with pool_runner.sh md5 $(md5sum < $R/pool_runner.sh | cut -c1-32)"; exit 0
  fi
  sleep 5
done
log "gave up after 72 h (never idle)"
