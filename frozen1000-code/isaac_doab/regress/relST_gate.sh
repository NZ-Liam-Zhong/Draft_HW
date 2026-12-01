#!/bin/bash
# evaluator 2: concurrent gates (user-approved, max 2): S = level1 carrier a4b32b18 (regress/), T = doab_eval tri1 6cb7a08e (regress_T/ copy)
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
( cd ~/rss/isaac_doab/regress && python3 run_suite.py --toolkit ~/rss/isaac_doab_relS --jobs 3 --upload > compare_relS.log 2>&1; echo GATE_DONE rc=$? >> compare_relS.log ) &
( cd ~/rss/isaac_doab/regress_T && python3 run_suite.py --toolkit ~/rss/isaac_doab_relT --jobs 3 --upload > compare_relT.log 2>&1; echo GATE_DONE rc=$? >> compare_relT.log ) &
wait
rm -f ~/rss/doab_level2gap/HOLD
