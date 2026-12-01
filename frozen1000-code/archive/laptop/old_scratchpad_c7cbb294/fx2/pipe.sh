#!/bin/bash
# pipe.sh SID GOAL(optional) : export staged twin -> staged/isaac, measure_start, level1 with GOAL (fixer2)
S=$1; G=$2; D=~/rss/fixes2/$S; cd ~/rss
rm -rf $D/staged/isaac $D/after; mkdir -p $D/after
python3 ~/rss/fixes/exp_twin.py $D/staged/twin $D/staged/isaac $D/after > $D/after/exp.out 2>&1
echo "EXPORT $(cat $D/after/reexport.json | tr -d '\n ' | cut -c1-400)" >> $D/pipe.log
OMNI_KIT_ACCEPT_EULA=YES nice -n 5 ~/rss/isaac/bin/python ~/rss/isaac_doab/measure_start.py --bundle $D/staged/isaac --twin $D/staged/twin --out $D/after/start > $D/after/start.log 2>&1
if [ -n "$G" ]; then
OMNI_KIT_ACCEPT_EULA=YES nice -n 5 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $D/staged/isaac --twin $D/staged/twin --goal $G --out $D/after/level1 > $D/after/level1.log 2>&1
fi
python3 ~/rss/fixes/r3_verify.py $S $D/after/summary.json start=$D/after/start ${G:+level1=$D/after/level1} reexport=$D/after/reexport.json > /dev/null 2>&1
echo "PIPEDONE $(date -u +%H:%MZ)" >> $D/pipe.log
