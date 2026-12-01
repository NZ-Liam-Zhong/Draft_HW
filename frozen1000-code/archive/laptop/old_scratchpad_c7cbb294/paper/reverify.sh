#!/bin/bash
# reverify.sh: independent re-export + Isaac check, on C with today's exporter, of the seeded random audit sample.
P=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/paper; S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
mkdir -p $P/reverify
while read s; do
  [ -s $P/reverify/$s.txt ] && continue
  ( bash $S/diag_scene.sh $s twin > $P/reverify/$s.txt 2>&1 ) &
  while [ $(jobs -r | wc -l) -ge 4 ]; do sleep 20; done
done < $P/audit_ids.txt
wait; echo "$(date +%T) reverify done" >> $P/reverify/DONE
