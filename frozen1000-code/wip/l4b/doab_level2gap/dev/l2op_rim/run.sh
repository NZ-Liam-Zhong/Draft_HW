#!/bin/bash
# 19:02Z: planner_lib a2e6f8bf = 269bb3d4 + held test scaled to grasp width (4 mm rim read as slip).
# l2op: 1ddaa g0 tray_off with planner_lib 269bb3d4 (080fcd5c + jaw-axis two-gripper pairs on round rims); was oblique-wall + plate-skin reject (080fcd5c; was 8f9b74ac = fleet 23ca8515 + planner_oblique_on_23ca8515.diff); other files = fleet copies.
# 11:00Z: uses own code/ copy (run_gap L2 = harness dir); earlier runs via l2op_1ddaa/code loaded FLEET planner_lib (invalid test).
S=egoinfinity__Video_1ddaa6de304d; F=$HOME/rss/doab_level2gap/dev/l2op_rim; K=${1:-0}
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
echo "START $(date -u +%T)" > $F/logs/g$K.log
cd $F && PYTHONPATH=$HOME/rss/isaac_doab LEVEL2GAP_ROOT=$F/root LEVEL2GAP_HARNESS=$F/l2/level2.py ~/rss/robosimstudio/.venv/bin/python $F/code/run_gap.py $S $K --graph $F/graph --record --repeats 1 >> $F/logs/g$K.log 2>&1
echo "RUNDONE g$K rc=$? $(date -u +%T)" >> $F/logs/g$K.log
