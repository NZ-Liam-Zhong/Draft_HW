#!/bin/bash
for K in 23 11; do
LEVEL2GAP_HARNESS=/home/test/rss/isaac_doab/level2_dev_artfix/level2.py LEVEL2GAP_ROOT=/home/test/rss/doab_level2gap/dev/artfix/root ~/rss/robosimstudio/.venv/bin/python ~/rss/isaac_doab/level2gap/run_gap.py egoinfinity__d40ab1d18fd045e2ac0ba1a564e4dc43 $K --graph /home/test/rss/doab_level2gap/dev/grpfix/graphs/egoinfinity__d40ab1d18fd045e2ac0ba1a564e4dc43 --repeats 1 > /home/test/rss/doab_level2gap/dev/artfix/g$K.log 2>&1
echo "ARTDONE g$K" >> /home/test/rss/doab_level2gap/dev/artfix/g$K.log
done
