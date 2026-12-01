#!/bin/bash
# run1.sh TAG SID K [extra env as VAR=val ...]: one L2 gap run under the l2g_twist shadow HOME (h3), v2 runtime
tag=$1; sid=$2; k=$3; shift 3
D=/home/test/rss/fixes/f1r/l2g_twist; HH=$D/h3; G=/home/test/rss/doab_level2gap/dev/thr632/graphs
out=$D/root_$tag; mkdir -p $out/live
bash /home/test/rss/doab_level2gap/dev/l2g_capwait.sh
echo "start $(date -u +%H:%M:%S) load $(cut -d" " -f1 /proc/loadavg)"
env "$@" L2G_TWIST_LOG=$D/twist_$tag.jsonl MECH_TWIST_LOG=$D/twist_$tag.jsonl HOME=$HH LEVEL2GAP_ROOT=$out LEVEL2GAP_LIVE=$out/live nice -n 5 $HH/rss/robosimstudio/.venv/bin/python $HH/rss/isaac_doab/level2gap/run_gap.py $sid $k --graph $G/$sid --repeats 1 > $D/run_$tag.log 2>&1
echo "end $(date -u +%H:%M:%S) rc $?"
