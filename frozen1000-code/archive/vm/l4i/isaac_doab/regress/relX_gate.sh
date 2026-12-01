#!/bin/bash
# evaluator 2: gate X = tri1 b_set doab_eval f4912395 (base live 3bd43550); queued after gate W (one gate at a time on l4i)
cd ~/rss/isaac_doab/regress
until grep -q GATE_DONE compare_relW.log 2>/dev/null; do sleep 60; done
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
python3 run_suite.py --toolkit ~/rss/isaac_doab_relX --jobs 3 --upload > compare_relX.log 2>&1
echo GATE_DONE rc=$? >> compare_relX.log
rm -f ~/rss/doab_level2gap/HOLD
