#!/bin/bash
# ep3: edge_push v3 (mech_prims 9fd... v4 cap 0.4L; window stall test + stroke covers the start gap) on EM1-0114 g9, gc_merged c7c7e6ae
R=~/rss/doab_level2gap/dev/ep3
LEVEL2GAP_ROOT=$R/root nice -n 5 ~/rss/robosimstudio/.venv/bin/python $R/code/run_gap.py caryx__EM1-0114 9 --graph $R/graphs/caryx__EM1-0114 --repeats 1 > $R/logs/g9.log 2>&1
echo "EPDONE $(tail -1 $R/logs/g9.log | cut -c1-600)" >> $R/ep.out
