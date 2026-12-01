#!/bin/bash
# l2op: 1ddaa g0 with planner_lib pick_two_pair 2D-COM fix (dev 22495e49, base 23ca8515), fleet level2.py bb1f303d copy.
# Waits for the 1ddaa diagnosis run (PID 1539771, same twin dir) to end, then capwait.
S=egoinfinity__Video_1ddaa6de304d; F=$HOME/rss/doab_level2gap/dev/l2op_tray; K=${1:-0}
while kill -0 1539771 2>/dev/null; do sleep 30; done
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
echo "START $(date -u +%T)" > $F/logs/g$K.log
cd $F && PYTHONPATH=$HOME/rss/isaac_doab LEVEL2GAP_ROOT=$F/root LEVEL2GAP_HARNESS=$F/l2/level2.py ~/rss/robosimstudio/.venv/bin/python $HOME/rss/doab_level2gap/dev/l2op_1ddaa/code/run_gap.py $S $K --graph $F/graph --record --repeats 1 >> $F/logs/g$K.log 2>&1
echo "RUNDONE g$K rc=$? $(date -u +%T)" >> $F/logs/g$K.log
