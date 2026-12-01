#!/bin/bash
# evaluator 2: clasps_5c4a7756 timeout triage (relFP + relSW both timed out; passed in CX2 08:24Z): live vs SW toolkit, single case, no upload
cd ~/rss/isaac_doab/regress
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
for tk in isaac_doab isaac_doab_relSW; do echo "== $tk $(date -u +%H:%M:%S)"; python3 run_suite.py --toolkit ~/rss/$tk --jobs 1 --only clasps_5c4a7756 2>&1 | tail -4; echo "== end $(date -u +%H:%M:%S)"; done > compare_relCL.log 2>&1
echo GATE_DONE >> compare_relCL.log
rm -f ~/rss/doab_level2gap/HOLD
