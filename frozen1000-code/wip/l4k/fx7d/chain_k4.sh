#!/bin/bash
# chain_k4.sh: 898c69ae base->dev (3 h caps), then GX011068 pull + base->dev (3 h caps). Sequential, one Isaac job.
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
cd ~/rss/fx7d; B=gs://rss-frozen1000-sync
C=cmp/egoinfinity__898c69aef4b543dd83b519b8462f6d53
for v in base dev; do D=~/rss/fx7d/doab_base; [ $v = dev ] && D=~/rss/fx7d/doab_dev2
  [ -d $C/$v ] && mv $C/$v $C/${v}_to2400; mv $C/$v.log $C/${v}_to2400.log 2>/dev/null
  ./l1run_long.sh $D $C/isaac $C/twin $C/goal/goal.json $C/$v; done
touch $C/done2; echo "DONE2 898c69ae"
sid=egoinfinity__GX011068_773772c0fb18; C=cmp/$sid; rm -f $C/MOVED_TO_L4G
gsutil -q -m cp -r $B/to_gcp/doability/$sid/isaac $B/to_gcp/doability/$sid/twin $C/ > $C/pull.log 2>&1
gsutil -q -m cp -r $B/from_gcp/doability_level1/$sid/doability $C/ >> $C/pull.log 2>&1; mv $C/doability $C/goal
[ -f $C/goal/goal.json ] || { echo "NOGOAL $sid"; exit 1; }
for v in base dev; do D=~/rss/fx7d/doab_base; [ $v = dev ] && D=~/rss/fx7d/doab_dev2
  ./l1run_long.sh $D $C/isaac $C/twin $C/goal/goal.json $C/$v; done
touch $C/done2; echo "DONE2 $sid"; echo CHAINDONE
