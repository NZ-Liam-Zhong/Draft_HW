#!/bin/bash
# cmp_lane.sh LIST : per scene pull bundle/twin/goal, then level1 base (deployed copy) and dev (volume bind pose), one at a time.
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
cd ~/rss/fx7d; B=gs://rss-frozen1000-sync
while read sid; do
  [ -z "$sid" ] && continue
  C=cmp/$sid; mkdir -p cmp; mkdir $C 2>/dev/null || continue
  gsutil -q -m cp -r $B/to_gcp/doability/$sid/isaac $B/to_gcp/doability/$sid/twin $C/ > $C/pull.log 2>&1
  if [ "$sid" = egoinfinity__raw_88898040dccf ]; then
    mkdir -p $C/goal; gsutil -q -m cp "$B/fixes_staged/$sid/*.json" "$B/fixes_staged/$sid/*.npy" $C/goal/ >> $C/pull.log 2>&1; G=$C/goal/goal_used.json
  else
    gsutil -q -m cp -r $B/from_gcp/doability_level1/$sid/doability $C/ >> $C/pull.log 2>&1; mv $C/doability $C/goal; G=$C/goal/goal.json
  fi
  [ -f "$G" ] || { echo "NOGOAL $sid"; continue; }
  for v in base dev; do
    D=~/rss/fx7d/doab_base; [ $v = dev ] && D=~/rss/fx7d/doab_dev2
    timeout 2400 ~/rss/isaac/bin/python $D/level1.py --bundle $C/isaac --twin $C/twin --goal $G --out $C/$v > $C/$v.log 2>&1
    echo "rc=$?" >> $C/$v.log
  done
  touch $C/done; echo "DONE $sid"
done < "$1"
echo LISTDONE
