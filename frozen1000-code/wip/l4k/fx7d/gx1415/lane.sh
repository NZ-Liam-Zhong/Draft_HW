#!/bin/bash
# lane.sh LIST : per scene pull twin+goal, export base (live c3dacc18) and dev (friction effort), level1 (live 38e81019) on each.
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
G=~/rss/fx7d/gx1415; B=gs://rss-frozen1000-sync
while read sid; do
  [ -z "$sid" ] && continue
  C=$G/cmp/$sid; mkdir -p $G/cmp; mkdir $C 2>/dev/null || continue
  gsutil -q -m cp -r $B/to_gcp/doability/$sid/twin $C/ > $C/pull.log 2>&1
  gsutil -q cp $B/from_gcp/doability_level1/$sid/doability/goal.json $C/goal.json >> $C/pull.log 2>&1
  [ -f $C/goal.json ] || { echo "NOGOAL $sid"; continue; }
  for v in base dev; do
    P=$G/pipe_base; [ $v = dev ] && P=$G/pipe_dev
    $G/exp.sh $P $C/twin $C/exp_$v
    timeout 3600 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $C/exp_$v --twin $C/twin --goal $C/goal.json --out $C/l1_$v > $C/l1_$v.log 2>&1
    echo "rc=$?" >> $C/l1_$v.log
  done
  touch $C/done; echo "DONE $sid"
done < "$1"
echo LISTDONE
