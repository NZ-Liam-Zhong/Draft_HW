#!/bin/bash
# evaluator 2: gate T crease cases on l4i (l4m exporter lacks crease_runtime)
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
cd ~/rss/isaac_doab/regress_T
python3 run_suite.py --toolkit ~/rss/isaac_doab_relT --jobs 2 --only crease_7543_open110,crease_7543_sub10 > compare_relT_crease.log 2>&1
echo GATE_DONE rc=$? >> compare_relT_crease.log
rm -f ~/rss/doab_level2gap/HOLD
