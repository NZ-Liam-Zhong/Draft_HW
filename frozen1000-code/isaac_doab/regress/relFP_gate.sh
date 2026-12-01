#!/bin/bash
# evaluator 2: gate FP = tri1 fpen doab_eval c35bc075 (base live f4912395), level1 suite
cd ~/rss/isaac_doab/regress
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
python3 run_suite.py --toolkit ~/rss/isaac_doab_relFP --jobs 3 --upload > compare_relFP.log 2>&1
echo GATE_DONE rc=$? >> compare_relFP.log
rm -f ~/rss/doab_level2gap/HOLD
