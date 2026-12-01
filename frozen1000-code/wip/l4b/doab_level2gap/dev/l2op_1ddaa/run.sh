#!/bin/bash
# l2op: 1ddaa g0 diagnosis of tray_off (fleet level2gap code, cached graph). Waits for a gap slot via capwait.
S=egoinfinity__Video_1ddaa6de304d; F=~/rss/doab_level2gap/dev/l2op_1ddaa; K=${1:-0}
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
echo "START $(date -u +%T)" > $F/logs/g$K.log
cd $F && LEVEL2GAP_ROOT=$F/root ~/rss/robosimstudio/.venv/bin/python $F/code/run_gap.py $S $K --graph $F/graph --record --repeats 1 >> $F/logs/g$K.log 2>&1
echo "RUNDONE g$K rc=$? $(date -u +%T)" >> $F/logs/g$K.log
