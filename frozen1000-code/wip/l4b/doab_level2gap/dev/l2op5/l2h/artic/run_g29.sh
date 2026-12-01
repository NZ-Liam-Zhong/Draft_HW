#!/bin/bash
# L2h: articulated grasp fix (ext_patches 5/5b/5c) on 3da8c7b7 g29, dev root/live, no upload
D=~/rss/doab_level2gap/dev/l2h_artic
echo "wait $(date -u +%T)" > $D/logs/g29.out
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
echo "start $(date -u +%T) load $(cut -d' ' -f1 /proc/loadavg)" >> $D/logs/g29.out
LEVEL2GAP_ROOT=$D/root LEVEL2GAP_LIVE=$D/live nice -n 5 ~/rss/robosimstudio/.venv/bin/python $D/code/run_gap.py egoinfinity__3da8c7b7b1f149b1946de8d18a06c743 29 --graph $D/root/egoinfinity__3da8c7b7b1f149b1946de8d18a06c743/graph --repeats 1 --record > $D/logs/g29.log 2>&1
echo "end $(date -u +%T) rc $?" >> $D/logs/g29.out
tail -1 $D/logs/g29.log | cut -c1-600 >> $D/logs/g29.out
echo G29DONE >> $D/logs/g29.out
