#!/bin/bash
# l2op sticky twist re-test (l4b): fleet level2gap + mech_prims 2852c47f (90a24824 + palm sweep + sticky needs_tool), fleet level2 / runtime
sid=$1; k=$2; W=$HOME/rss/doab_level2gap/dev/l2op_sticky; J=$W/jobs/${sid}__g$k
G=$HOME/rss/doab_level2gap/$sid/graph; [ -f $G/workflow.json ] || G=$HOME/rss/doab_level2gap/dev/thr632/graphs/$sid
mkdir -p $J/root $J/live; rm -rf $J/graph; cp -r $G $J/graph; rm -rf $J/graph/_check
bash $HOME/rss/doab_level2gap/dev/l2g_capwait.sh
echo "start $(date -u +%FT%TZ) load $(cut -d' ' -f1 /proc/loadavg) mech_prims $(md5sum < $W/code/mech_prims.py | cut -c1-8) runtime $(md5sum < $HOME/rss/isaac_doab/level2/mech_runtime.py | cut -c1-8) graph $(md5sum < $J/graph/workflow.json | cut -c1-8)" > $J/run.out
cd $W/code && PYTHONPATH=$HOME/rss/isaac_doab LEVEL2GAP_ROOT=$J/root LEVEL2GAP_LIVE=$J/live nice -n 5 $HOME/rss/robosimstudio/.venv/bin/python $W/code/run_gap.py $sid $k --graph $J/graph --repeats 1 > $J/run.log 2>&1
echo "end $(date -u +%FT%TZ) rc $?" >> $J/run.out
tail -1 $J/run.log | cut -c1-800 >> $J/run.out
echo JOBDONE >> $J/run.out
