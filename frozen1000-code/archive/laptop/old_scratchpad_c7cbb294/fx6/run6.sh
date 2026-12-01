#!/bin/bash
# run6.sh SID GOAL TAG : level1 + measure_start on staged_twin with src/isaac (fixer6)
S=$1; G=$(readlink -f $2); T=$3; D=~/rss/fixes6/$S; cd $D || exit 1; mkdir -p $T
run(){ OMNI_KIT_ACCEPT_EULA=YES nice -n 5 timeout 1800 ~/rss/isaac/bin/python "$@"; }
run ~/rss/isaac_doab/level1.py --bundle $D/src/isaac --twin $D/staged_twin --goal $G --out $T/level1 > $T/l1.log 2>&1
run ~/rss/isaac_doab/measure_start.py --bundle $D/src/isaac --twin $D/staged_twin --out $T/start > $T/start.log 2>&1
python3 ~/rss/fixes6/sum6.py $T
