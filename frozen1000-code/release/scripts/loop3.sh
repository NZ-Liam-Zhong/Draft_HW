#!/bin/bash
S=$1; export PATH=$S/bin:$PATH; END=$(date -d '2026-11-13T20:00:00Z' +%s)
sleep 2700
while [ $(date +%s) -lt $END ]; do
  [ -e $S/STOP ] && { echo LOOP_STOPPED; exit 0; }
  while pgrep -f "^/bin/bash $S/scripts/cycle.sh" >/dev/null; do sleep 30; done
  nice -n 19 $S/scripts/cycle.sh $S 2>&1
  echo "CYCLE_END $(date +%T) released_total=$(wc -l < $S/released.txt)"
  sleep 2700
done
echo LOOP_DONE
