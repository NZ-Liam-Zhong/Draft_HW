#!/bin/bash
# hourly L1_STATUS + marker sync (coordinator 2026-11-17) until 2026-11-22T18:00Z (user standing approval 2026-11-20); runs under the release lock inside the script
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release; END=$(date -d '2026-11-22T18:00:00Z' +%s)
while [ $(date +%s) -lt $END ]; do
  sleep 3600
  [ -e $S/HOLD_ALL ] && { echo "$(date -u +%FT%TZ) skip (HOLD_ALL)"; continue; }
  nice -n 19 python3 -I $S/scripts/l1status_sync.py $S --apply 2>&1 | tail -1
done
