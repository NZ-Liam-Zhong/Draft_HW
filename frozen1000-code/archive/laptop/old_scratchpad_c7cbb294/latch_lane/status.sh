#!/bin/bash
# latch1 lane at a glance: runner, current scene, counts, last digest lines
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
ssh -n -o BatchMode=yes rss-c-u 'R=/home/rss/latch1; echo "runner: $(pgrep -f "[r]unner.py --retrofit $R/" | head -1 || echo none)"; tail -2 $R/runner/run.out; echo "finished: $(ls -d $R/results/*/status.json 2>/dev/null | wc -l) / 64"; df -i /autodl-fs/data | tail -1 | awk "{print \"shared disk free files: \"\$4}"' 2>&1 | grep -v setlocale
echo "pull loop: $(ps -eo pid,args | grep -E '^ *[0-9]+ bash \./pull_retrofits_latch1' | awk '{print $1}')   push loop: $(ps -eo pid,args | grep -E '^ *[0-9]+ bash \./push_latch1' | awk '{print $1}')"
echo "delivered: $(grep -c " DELIVERED (" $S/latch_lane_digest.txt)  failed: $(grep -c " FAILED: " $S/latch_lane_digest.txt)"
tail -5 $S/latch_lane_digest.txt
