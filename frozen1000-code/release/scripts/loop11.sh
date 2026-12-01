#!/bin/bash
S=$1; echo "LOOP11 start $(date -u +%FT%TZ) END=2026-11-18T06:00:00Z pid $$"; export PATH=$S/bin:$PATH; END=$(date -d '2026-11-18T06:00:00Z' +%s)
while [ $(date +%s) -lt $END ]; do
  [ -e $S/STOP ] && { echo LOOP_STOPPED; exit 0; }
  nice -n 19 $S/scripts/cycle.sh $S 2>&1
  nice -n 19 $S/scripts/extra_cycle.sh $S 2>&1
  echo "CYCLE_END $(date +%T) released_total=$(wc -l < $S/released.txt)"
  sleep 2700
done
echo LOOP_DONE
