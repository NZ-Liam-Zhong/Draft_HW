#!/bin/bash
# l1only.sh SID GOAL : level1 on staged bundle + summary (fixer2)
S=$1; G=$2; D=~/rss/fixes2/$S; cd ~/rss; rm -rf $D/after/level1
OMNI_KIT_ACCEPT_EULA=YES nice -n 5 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $D/staged/isaac --twin $D/staged/twin --goal $G --out $D/after/level1 > $D/after/level1.log 2>&1
python3 ~/rss/fixes/r3_verify.py $S $D/after/summary.json start=$D/after/start level1=$D/after/level1 reexport=$D/after/reexport.json > /dev/null 2>&1
echo "L1DONE $(date -u +%H:%MZ)" >> $D/pipe.log
