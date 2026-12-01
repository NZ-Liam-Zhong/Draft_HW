#!/bin/bash
# evaluator 2: doab_eval tri1 gate (6cb7a08e on 9aaf819a; closed-rope snap + rope landmark start/end); queued after relS
cd ~/rss/isaac_doab/regress
until grep -q GATE_DONE compare_relS.log 2>/dev/null; do sleep 30; done
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
python3 run_suite.py --toolkit ~/rss/isaac_doab_relT --jobs 3 --upload > compare_relT.log 2>&1
echo GATE_DONE rc=$? >> compare_relT.log
rm -f ~/rss/doab_level2gap/HOLD
