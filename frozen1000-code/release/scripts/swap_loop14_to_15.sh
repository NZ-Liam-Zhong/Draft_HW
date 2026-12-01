#!/bin/bash
# wait for loop14 (PID 3068657, past its END, finishing its last cycle) to exit, then start loop15 (user standing approval 2026-11-20)
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release
while kill -0 3068657 2>/dev/null; do sleep 30; done
[ -e $S/STOP ] && { echo "$(date -u +%FT%TZ) swap14to15: STOP present, not starting" >> $S/HOLD_NOTES.txt; exit 0; }
setsid /bin/bash $S/scripts/loop15.sh $S >> $S/loop.log 2>&1 < /dev/null &
echo "$(date -u +%FT%TZ) LOOP15 started (END 2026-11-22T18:00Z; user standing approval relayed 2026-11-20) after loop14 exit" >> $S/HOLD_NOTES.txt
