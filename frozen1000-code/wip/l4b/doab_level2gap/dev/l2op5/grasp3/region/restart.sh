#!/bin/bash
R=~/rss/doab_level2gap/dev/region
for p in $(pgrep -f "region/val\.sh|region/code/run_gap\.py|region/level2/level2\.py"); do [ $p != $$ ] && kill $p 2>/dev/null; done
sleep 3
if [ -d $R/level2 ]; then rm -rf ~/rss/isaac_doab/level2_dev_region; mv $R/level2 ~/rss/isaac_doab/level2_dev_region; fi
sed -i "s|LEVEL2GAP_L2=\$R/level2|LEVEL2GAP_L2=/home/test/rss/isaac_doab/level2_dev_region|" $R/val.sh
grep -o "LEVEL2GAP_L2=[^ ]*" $R/val.sh
md5sum ~/rss/isaac_doab/level2_dev_region/planner_lib.py | cut -c1-8
rm -rf $R/root; rm -f $R/logs/*
cd $R; nohup ./val.sh > rv2.out 2>&1 < /dev/null &
echo started
