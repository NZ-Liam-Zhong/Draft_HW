#!/bin/bash
# evaluator 2: gate U (tri1: doab_eval 3bd43550 on 6cb7a08e, level1 91b54a6f on a4b32b18); queued after the stamp-library gate
cd ~/rss/isaac_doab/regress
until grep -qE "copy_pyc|WRONG" ~/rss/ev2_libgate/compare_lib.log 2>/dev/null; do sleep 30; done
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
python3 run_suite.py --toolkit ~/rss/isaac_doab_relU --jobs 3 --upload > compare_relU.log 2>&1
echo GATE_DONE rc=$? >> compare_relU.log
rm -f ~/rss/doab_level2gap/HOLD
