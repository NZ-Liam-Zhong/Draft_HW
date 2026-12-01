#!/bin/bash
# L2g: validate the fence_scoop port on FLEET bases (level2gap copy + mech_prims d8057606 + connector fd38c9ae), EM1-0114 g9
R=~/rss/doab_level2gap/dev/fscoop
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
echo "start $(date -u +%T) load $(cut -d' ' -f1 /proc/loadavg)" > $R/logs/port.out
LEVEL2GAP_ROOT=$R/root_port nice -n 5 ~/rss/robosimstudio/.venv/bin/python $R/port/run_gap.py caryx__EM1-0114 9 --graph $R/graphs/caryx__EM1-0114 --repeats 1 --record > $R/logs/port.log 2>&1
echo "end $(date -u +%T) rc $?" >> $R/logs/port.out
tail -1 $R/logs/port.log | cut -c1-500 >> $R/logs/port.out
echo PORTDONE >> $R/logs/port.out
