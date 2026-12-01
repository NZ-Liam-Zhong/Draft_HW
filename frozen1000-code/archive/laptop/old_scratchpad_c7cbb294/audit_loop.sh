#!/bin/bash
# Audit new deliveries every 10 minutes (2026-11-05).
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
while true; do timeout 900 python3 -I $S/audit_new.py $(date -d "2026-11-04 17:00" +%s) >> $S/audit_loop.out 2>&1; sleep 600; done
