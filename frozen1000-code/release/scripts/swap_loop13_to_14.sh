#!/bin/bash
# user approval 2026-11-19 (relayed by coordinator): swap loop13 (PID 3175597) -> loop14 (END 2026-11-20T18:00Z)
# at loop13's post-cycle sleep; kill that PID (and its own sleep child) only; never mid-cycle.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release; P=3175597
while kill -0 $P 2>/dev/null; do
  kids=$(ps -o args= --ppid $P)
  if [ "$kids" = "sleep 2700" ] && flock -n $S/.cycle.lock true; then
    sp=$(ps -o pid= --ppid $P); kill $P; sleep 1; kill $sp 2>/dev/null
    echo "SWAP $(date -u +%FT%TZ) killed loop13 $P (+its sleep $sp)"; break
  fi
  sleep 20
done
nohup nice -n 19 $S/scripts/loop14.sh $S >> $S/loop.log 2>&1 &
echo "SWAP started loop14 pid $! $(date -u +%FT%TZ)"
