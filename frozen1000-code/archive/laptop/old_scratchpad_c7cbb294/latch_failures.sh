#!/bin/bash
# latch_failures.sh: tally of printer latch retrofits from latch_lane_digest.txt (C + E): delivered, failed (reason), warnings.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; D=$S/latch_lane_digest.txt
DL='^\S+ \S+ \S+ DELIVERED'; FL='^\S+ \S+ \S+ FAILED'
echo "delivered: $(grep -cE "$DL" $D)  failed: $(grep -cE "$FL" $D)  of 64"
echo "-- failed:"; grep -E "$FL" $D | sed -E 's/^(\S+ \S+) (\S+) FAILED[^:]*: /\2 | /' | cut -c1-200
echo "-- delivered with a warning:"; grep -E "$DL" $D | grep WARN | sed -E 's/^\S+ \S+ (\S+) .*WARN: /\1 | /' | cut -c1-160
