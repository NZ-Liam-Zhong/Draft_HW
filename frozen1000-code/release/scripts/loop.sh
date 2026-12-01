#!/bin/bash
S=$1; END=$(date -d '2026-11-13T12:00:00Z' +%s)
while [ $(date +%s) -lt $END ]; do
  sleep 2700
  [ -e $S/STOP ] && { echo LOOP_STOPPED; exit 0; }
  nice -n 19 $S/scripts/cycle.sh $S 2>&1
  echo "CYCLE_END $(date +%T) released_total=$(wc -l < $S/released.txt)"
done
echo LOOP_DONE
