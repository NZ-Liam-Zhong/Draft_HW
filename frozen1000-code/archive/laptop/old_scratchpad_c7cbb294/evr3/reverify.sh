#!/bin/bash
# reverify.sh <toolkit> <out> <sid...>: staged start agreement + staged goal L1 (fresh twin_info: the timed-out pose map is retried)
TK=$1; OUT=$2; shift 2; F=~/rss/fixes
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1
mkdir -p $OUT
for s in "$@"; do
  d=$OUT/$s; rm -rf $d; mkdir -p $d; S=$F/$s/staged
  rsync -a --exclude doability $S/twin/ $d/twin/
  timeout 2400 ~/rss/isaac/bin/python $TK/measure_start.py --bundle $S/isaac --twin $d/twin --out $d/start > $d/start.log 2>&1
  g=""; for c in $F/$s/_pub/goal_used.json $F/$s/l1_goal.json $F/$s/goal_used_r4.json $F/$s/goal_l1.json $F/$s/goal_fixed.json; do [ -f $c ] && { g=$c; break; }; done
  [ -n "$g" ] && timeout 2400 ~/rss/isaac/bin/python $TK/level1.py --bundle $S/isaac --twin $d/twin --goal $g --out $d/l1 > $d/l1.log 2>&1
  echo "$s goal=$g" >> $OUT/finished.txt
done
echo ALLDONE >> $OUT/finished.txt
