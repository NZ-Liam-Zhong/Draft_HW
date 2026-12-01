#!/bin/bash
# cmp_lane.sh LIST: old vs new exporter on each scene (claim by mkdir). old = deployed exporter, new = f1j/proto.
cd ~/rss/fixes; B=gs://rss-frozen1000-sync
while read sid; do
  [ -z "$sid" ] && continue
  C=f1j/cmp/$sid; mkdir -p f1j/cmp; mkdir $C 2>/dev/null || continue
  gcloud storage cp -r $B/to_gcp/doability/$sid/isaac $B/to_gcp/doability/$sid/twin $C/ > $C/pull.log 2>&1
  gcloud storage cp $B/from_gcp/doability_level1/$sid/doability/goal.json $C/goal.json >> $C/pull.log 2>&1
  for v in old new; do
    mkdir -p $C/$v/shipped $C/$v/staged; cp -a $C/isaac $C/twin $C/$v/shipped/; cp -a $C/twin $C/$v/staged/
    if [ $v = new ]; then export FIX_PYPATH=$HOME/rss/fixes/f1j/proto; else unset FIX_PYPATH; fi
    python3 fixv.py run $C/$v after --reexport --goal $PWD/$C/goal.json > $C/$v.out 2>&1
    rm -rf $C/$v/shipped
  done
  rm -rf $C/isaac $C/twin
  touch $C/done
done < "$1"
