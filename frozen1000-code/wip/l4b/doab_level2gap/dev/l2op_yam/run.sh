#!/bin/bash
# YAM home (retract) dev test: live level2gap code + dev level2.py (l2/), one group. usage: run.sh SID K
S=$1; K=$2; P=~/rss/doab_level2gap/dev/l2op_yam
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
cd ~/rss/isaac_doab/level2gap && LEVEL2GAP_HARNESS=$P/l2/level2.py LEVEL2GAP_ROOT=$P/root nice -n 5 ~/rss/robosimstudio/.venv/bin/python run_gap.py $S $K --graph $HOME/rss/doab_level2gap/$S/graph --record --repeats 1 > $P/logs/${S##*__}_g$K.log 2>&1
echo DONE >> $P/logs/${S##*__}_g$K.log
