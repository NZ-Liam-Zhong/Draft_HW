#!/bin/bash
# evaluator 2: combined exporter gate, level1 suite: level1 4bcebad0 + mech_runtime bc43c9ce on the live toolkit
cd ~/rss/isaac_doab/regress
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
python3 run_suite.py --toolkit ~/rss/isaac_doab_relCX --jobs 3 --upload > compare_relCX.log 2>&1
echo GATE_DONE rc=$? >> compare_relCX.log
rm -f ~/rss/doab_level2gap/HOLD
