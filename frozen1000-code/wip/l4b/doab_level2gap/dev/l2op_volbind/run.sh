#!/bin/bash
# l2op: level2.py volume_bind_pose test (fixer 7d helper) on GX011217 g$K, fleet level2gap code, cached graph.
S=egoinfinity__GX011217_c9e32b10c848; F=/home/test/rss/doab_level2gap/dev/l2op_volbind; K=${1:-0}
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
echo "START $(date -u +%T)" > $F/logs/g$K.log
cd $F && PYTHONPATH=$HOME/rss/isaac_doab LEVEL2GAP_ROOT=$F/root LEVEL2GAP_HARNESS=$F/l2/level2.py ~/rss/robosimstudio/.venv/bin/python $F/gap/run_gap.py $S $K --graph $F/graph --record --repeats 1 >> $F/logs/g$K.log 2>&1
echo "RUNDONE g$K rc=$? $(date -u +%T)" >> $F/logs/g$K.log
