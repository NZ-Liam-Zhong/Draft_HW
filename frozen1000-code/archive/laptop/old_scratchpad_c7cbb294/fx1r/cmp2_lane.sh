#!/bin/bash
# cmp2_lane.sh LIST: the fixer-1r exporter (f1r/proto2: 1j's screw fix + the carrier slide hold) on each scene -> f1j/cmp2/<sid>/new2.out
# (old = the deployed exporter's result is f1j/cmp/<sid>/old.out from cmp_lane.sh; scenes without one get old here too). Claim by mkdir.
cd ~/rss/fixes; B=gs://rss-frozen1000-sync
while read sid; do
  [ -z "$sid" ] && continue
  C=f1j/cmp2/$sid; mkdir -p f1j/cmp2; mkdir $C 2>/dev/null || continue
  gcloud storage cp -r $B/to_gcp/doability/$sid/isaac $B/to_gcp/doability/$sid/twin $C/ > $C/pull.log 2>&1
  gcloud storage cp $B/from_gcp/doability_level1/$sid/doability/goal.json $C/goal.json >> $C/pull.log 2>&1
  vs="new2"; [ -s f1j/cmp/$sid/old.out ] || vs="old new2"
  for v in $vs; do
    mkdir -p $C/$v/shipped $C/$v/staged; cp -a $C/isaac $C/twin $C/$v/shipped/; cp -a $C/twin $C/$v/staged/
    if [ $v = new2 ]; then export FIX_PYPATH=$HOME/rss/fixes/f1r/proto2; else unset FIX_PYPATH; fi
    nice -n 5 python3 fixv.py run $C/$v after --reexport --goal $PWD/$C/goal.json > $C/$v.out 2>&1
    rm -rf $C/$v/shipped
  done
  rm -rf $C/isaac $C/twin
  touch $C/done
done < "$1"
