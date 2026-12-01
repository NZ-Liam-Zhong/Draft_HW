#!/bin/bash
# evaluator2: WINDOW-1 combined check, level1 suite on the LIVE toolkit (no upload), with per-case seconds
cd ~/rss/isaac_doab/regress
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
T0=$(date +%s); python3 run_suite.py --toolkit ~/rss/isaac_doab --jobs 3 > compare_relW1.log 2>&1
echo "GATE_DONE rc=$? wall_s=$(( $(date +%s)-T0 ))" >> compare_relW1.log
rm -f ~/rss/doab_level2gap/HOLD
