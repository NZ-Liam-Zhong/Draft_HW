#!/bin/bash
# fscoop dev run: one at a time, capped, niced, no upload
R=~/rss/doab_level2gap/dev/fscoop; N=$1
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
echo "start $(date -u +%T) load $(cut -d' ' -f1 /proc/loadavg)" > $R/logs/run$N.out
LEVEL2GAP_ROOT=$R/root nice -n 5 ~/rss/robosimstudio/.venv/bin/python $R/code/run_gap.py caryx__EM1-0114 9 --graph $R/graphs/caryx__EM1-0114 --repeats 1 --record > $R/logs/run$N.log 2>&1
echo "end $(date -u +%T) rc $?" >> $R/logs/run$N.out
tail -1 $R/logs/run$N.log | cut -c1-400 >> $R/logs/run$N.out
