#!/bin/bash
# l1b.sh BUNDLE GOAL OUT [MS=0] : official level1 (+ measure_start if MS=1) on an eval bundle dir (fixer2m)
S=$(readlink -f $1); G=$(readlink -f $2); O=$3; mkdir -p $(dirname $O)
if [ "$MS" = 1 ]; then OMNI_KIT_ACCEPT_EULA=YES nice -n 5 timeout 1800 ~/rss/isaac/bin/python ~/rss/isaac_doab/measure_start.py --bundle $S --task $S/doab/task_rss.json --info $S/doab/doab_info.json --out ${O}_start > ${O}_start.log 2>&1; fi
OMNI_KIT_ACCEPT_EULA=YES nice -n 5 timeout 1800 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $S --task $S/doab/task_rss.json --info $S/doab/doab_info.json --goal $G --out $O > $O.log 2>&1
echo "$(date -u +%H:%M) $S $O done rc=$?" >> ~/rss/fixes2/f2k/l1.log
