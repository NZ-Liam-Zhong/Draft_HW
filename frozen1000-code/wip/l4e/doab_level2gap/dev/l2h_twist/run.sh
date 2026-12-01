#!/bin/bash
# L2h: in-order validation of the twist fix (mech_prims 90a24824 = d8057606 + twist fix) on fleet code, 019fd5fb g2; expect needs_tool
D=/home/test/rss/doab_level2gap/dev/l2h_twist
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
echo "start $(date -u +%T)" > $D/logs/run.out
LEVEL2GAP_ROOT=$D/root LEVEL2GAP_LIVE=$D/live nice -n 5 ~/rss/robosimstudio/.venv/bin/python $D/code/run_gap.py openaoe__raw_019fd5fb-cffa-4e2e-a481-a229fc4acaaf_seg_1__t0083 2 --graph $D/graph --repeats 1 --record > $D/logs/g2.log 2>&1
echo "end $(date -u +%T) rc $?" >> $D/logs/run.out
tail -1 $D/logs/g2.log | cut -c1-600 >> $D/logs/run.out
echo TWDONE >> $D/logs/run.out
