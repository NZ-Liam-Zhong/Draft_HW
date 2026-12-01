#!/bin/bash
# run579.sh GOAL TAG
D=~/rss/fixes6/GX011579; G=$(readlink -f $1); T=$D/$2; mkdir -p $T; S=$D/pkg
run(){ OMNI_KIT_ACCEPT_EULA=YES nice -n 5 timeout 1800 ~/rss/isaac/bin/python "$@"; }
A="--bundle $S --task $D/task_rss.json --info $S/doab/doab_info.json"
run ~/rss/isaac_doab/level1.py $A --goal $G --out $T/level1 > $T/l1.log 2>&1
run ~/rss/isaac_doab/measure_start.py $A --out $T/start > $T/start.log 2>&1
python3 ~/rss/fixes6/sum6.py $T
