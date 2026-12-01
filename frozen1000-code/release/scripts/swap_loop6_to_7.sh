#!/bin/bash
# wait until loop6 (PID 3156227) is in its post-cycle sleep, kill that PID only, start loop7 (END 2026-11-15T18:00Z)
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release; P=3156227
while kill -0 $P 2>/dev/null; do
  kids=$(ps -o args= --ppid $P)
  if [ "$kids" = "sleep 2700" ] && flock -n $S/.cycle.lock true; then
    sp=$(ps -o pid= --ppid $P); kill $P; sleep 1; kill $sp 2>/dev/null
    echo "SWAP $(date -u +%FT%TZ) killed loop6 $P (+its sleep $sp)"; break
  fi
  sleep 20
done
nohup nice -n 19 $S/scripts/loop7.sh $S >> $S/loop.log 2>&1 &
echo "SWAP started loop7 pid $! $(date -u +%FT%TZ)"
