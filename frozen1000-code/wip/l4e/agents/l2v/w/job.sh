#!/bin/bash
# job.sh ARM SID K : one run_gap.py run with code_ARM, pinned post-split bundle, own root/live/graph copy, live runtime
arm=$1; sid=$2; k=$3; W=/home/test/rss/agents/l2v/w; J=$W/jobs/${arm}_${sid}__g$k
G=/home/test/rss/doab_level2gap/$sid/graph; [ -f $G/workflow.json ] || G=/home/test/rss/doab_level2gap/dev/thr632/graphs/$sid
mkdir -p $J/root $J/live; rm -rf $J/graph; cp -r $G $J/graph; rm -rf $J/graph/_check
echo "start $(date -u +%FT%TZ) load $(cut -d' ' -f1 /proc/loadavg) mech_prims $(md5sum < $W/code_$arm/mech_prims.py | cut -c1-8) runtime $(md5sum < /home/test/rss/isaac_doab/level2/mech_runtime.py | cut -c1-8) bundle $(md5sum < $W/bundles/$sid/isaac/scene.usda | cut -c1-8) graph $(md5sum < $J/graph/workflow.json | cut -c1-8)" > $J/run.out
LEVEL2GAP_ROOT=$J/root LEVEL2GAP_LIVE=$J/live nice -n 5 /home/test/rss/robosimstudio/.venv/bin/python $W/code_$arm/run_gap.py $sid $k --graph $J/graph --film $W/bundles/$sid/isaac --repeats 1 > $J/run.log 2>&1
echo "end $(date -u +%FT%TZ) rc $?" >> $J/run.out
tail -1 $J/run.log | cut -c1-800 >> $J/run.out
echo JOBDONE >> $J/run.out
