#!/bin/bash
# heartbeat.sh <minutes>: wake the session after N minutes, or earlier when a repair or cap re-export result lands
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; F="$S/pull_repairs.log $S/cap_reexport.log"
declare -A n; for f in $F; do n[$f]=$(cat $f 2>/dev/null | wc -l); done; end=$(( $(date +%s) + $1*60 ))
while [ $(date +%s) -lt $end ]; do
  for f in $F; do m=$(cat $f 2>/dev/null | wc -l)
    [ "$m" -gt "${n[$f]}" ] && { echo "$(date +%T) new in $(basename $f):"; tail -$((m-n[$f])) $f | cut -c1-200; exit 0; }
  done; sleep 60
done
echo "$(date +%T) heartbeat"
