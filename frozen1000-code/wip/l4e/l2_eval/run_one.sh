#!/bin/bash
s=$1; P=~/rss/l2_eval/$s
export OMNI_KIT_ACCEPT_EULA=YES L2_TASK=$P/doab/task_rss.json
~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle $P --task $P/doab/task_rss.json --info $P/doab/doab_info.json --routine ~/rss/isaac_doab/level2/pick_place_eval.py --out $P/level2 --record --camera view34 --grippers 1 --max-seconds 240 --doab-dir /home/test/rss/isaac_doab > $P/level2.log 2>&1
echo exit $? >> $P/level2.log
