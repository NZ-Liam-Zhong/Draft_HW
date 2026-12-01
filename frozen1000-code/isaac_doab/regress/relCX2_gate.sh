#!/bin/bash
# evaluator 2: combined exporter gate ROUND 2, level1 suite: level1 97b6dd0f + mech_runtime 25d55477; queued after relCX (one gate at a time on l4i)
cd ~/rss/isaac_doab/regress
until grep -q GATE_DONE compare_relCX.log 2>/dev/null; do sleep 60; done
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
python3 run_suite.py --toolkit ~/rss/isaac_doab_relCX2 --jobs 3 --upload > compare_relCX2.log 2>&1
echo GATE_DONE rc=$? >> compare_relCX2.log
rm -f ~/rss/doab_level2gap/HOLD
