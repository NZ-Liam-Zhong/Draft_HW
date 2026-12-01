#!/bin/bash
# evaluator 2: level1 carrier fix gate (a4b32b18 on 38e81019; Video_74b66f) -- waits for L2 gap ops to drain (HOLD set)
cd ~/rss/isaac_doab/regress
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
python3 run_suite.py --toolkit ~/rss/isaac_doab_relS --jobs 3 --upload > compare_relS.log 2>&1
echo GATE_DONE rc=$? >> compare_relS.log
rm -f ~/rss/doab_level2gap/HOLD
