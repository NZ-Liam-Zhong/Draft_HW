#!/bin/bash
# evaluator 2: verify jolt harness fix (imports from toolkit) on relT toolkit
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
cd ~/rss/isaac_doab/regress
python3 run_suite.py --toolkit ~/rss/isaac_doab_relT --jobs 3 --only rt_jolt_1ddaa_none,rt_jolt_1ddaa_tray,rt_jolt_1ddaa_frame_push,rt_jolt_1ddaa_frame_twist,rt_jolt_1ddaa_screw_below,rt_jolt_1ddaa_screw_above > compare_jolt_fix.log 2>&1
echo GATE_DONE rc=$? >> compare_jolt_fix.log
rm -f ~/rss/doab_level2gap/HOLD
