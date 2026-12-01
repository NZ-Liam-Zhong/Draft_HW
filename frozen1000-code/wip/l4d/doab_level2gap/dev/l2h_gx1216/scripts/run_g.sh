#!/bin/bash
# L2h dev run: GX011216 remapped graph, one group (arg 1), own ROOT + LIVE, no upload
S=egoinfinity__GX011216_3750233d3b71; D=~/rss/doab_level2gap/dev/l2h_gx1216; K=$1
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
echo START $(date -u +%T) >> $D/g$K.log
cd $D && LEVEL2GAP_ROOT=$D/root LEVEL2GAP_LIVE=$D/live nice -n 5 ~/rss/robosimstudio/.venv/bin/python ~/rss/isaac_doab/level2gap/run_gap.py $S $K --graph $D/graph --record --repeats 1 >> $D/g$K.log 2>&1
echo GDONE $(date -u +%T) >> $D/g$K.log
