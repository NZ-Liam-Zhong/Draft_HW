#!/bin/bash
# evaluator 2: gate SW = film agent level1 e065b31a (switch device_state retarget; base 97b6dd0f); queued after relFP
cd ~/rss/isaac_doab/regress
until grep -q GATE_DONE compare_relFP.log 2>/dev/null; do sleep 60; done
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
python3 run_suite.py --toolkit ~/rss/isaac_doab_relSW --jobs 3 --upload > compare_relSW.log 2>&1
echo GATE_DONE rc=$? >> compare_relSW.log
rm -f ~/rss/doab_level2gap/HOLD
