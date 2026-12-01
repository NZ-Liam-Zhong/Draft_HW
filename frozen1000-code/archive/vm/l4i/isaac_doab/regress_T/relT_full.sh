#!/bin/bash
# evaluator 2: full gate T on l4i, alone (doab_eval 6cb7a08e)
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
cd ~/rss/isaac_doab/regress_T
python3 run_suite.py --toolkit ~/rss/isaac_doab_relT --jobs 3 --upload > compare_relT_full.log 2>&1
echo GATE_DONE rc=$? >> compare_relT_full.log
rm -f ~/rss/doab_level2gap/HOLD
