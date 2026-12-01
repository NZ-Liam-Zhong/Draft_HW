#!/bin/bash
# evaluator 2: gate V = mech_runtime fe9961e8 (f7c tape/label peel; base 10991b7b) on the live toolkit
cd ~/rss/isaac_doab/regress
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
python3 run_suite.py --toolkit ~/rss/isaac_doab_relV --jobs 3 --upload > compare_relV.log 2>&1
echo GATE_DONE rc=$? >> compare_relV.log
rm -f ~/rss/doab_level2gap/HOLD
