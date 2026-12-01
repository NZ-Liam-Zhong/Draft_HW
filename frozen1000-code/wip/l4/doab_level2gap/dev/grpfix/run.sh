#!/bin/bash
R=/home/test/rss/doab_level2gap/dev/grpfix; S=egoinfinity__d40ab1d18fd045e2ac0ba1a564e4dc43
gcloud storage rsync -q gs://rss-frozen1000-sync/level2gap/graphs/$S $R/graphs/$S >/dev/null 2>&1
LEVEL2GAP_ROOT=$R/root ~/rss/robosimstudio/.venv/bin/python $R/code/run_gap.py $S 17 --graph $R/graphs/$S --repeats 1 > $R/g17.log 2>&1
echo GRPDONE >> $R/g17.log
