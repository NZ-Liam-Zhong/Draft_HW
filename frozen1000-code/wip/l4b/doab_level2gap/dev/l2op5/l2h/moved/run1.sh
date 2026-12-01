#!/bin/bash
# L2h dev run (one at a time, capped, niced, no upload): run1.sh SID K TAG
R=~/rss/doab_level2gap/dev/l2h_moved; SID=$1; K=$2; TAG=$3
mkdir -p $R/logs
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
echo "start $(date -u +%T) load $(cut -d' ' -f1 /proc/loadavg)" > $R/logs/$TAG.out
LEVEL2GAP_ROOT=$R/root LEVEL2GAP_LIVE=$R/live nice -n 5 ~/rss/robosimstudio/.venv/bin/python $R/code/run_gap.py $SID $K --graph $R/graphs/$SID --repeats 1 --record > $R/logs/$TAG.log 2>&1
echo "end $(date -u +%T) rc $?" >> $R/logs/$TAG.out
tail -1 $R/logs/$TAG.log | cut -c1-600 >> $R/logs/$TAG.out
echo RUNDONE >> $R/logs/$TAG.out
