#!/bin/bash
# band_lane.sh LIST: old (deployed exporter) and new (f7b/bandproto: rod pre-strain) re-export + measure_start + L1 per scene.
cd ~/rss/fixes; B=gs://rss-frozen1000-sync
while read sid; do
  [ -z "$sid" ] && continue
  C=f7b/bandcmp/$sid; mkdir -p f7b/bandcmp; mkdir $C 2>/dev/null || continue
  gcloud storage cp -r $B/to_gcp/doability/$sid/isaac $B/to_gcp/doability/$sid/twin $C/ > $C/pull.log 2>&1
  gcloud storage cp $B/from_gcp/doability_level1/$sid/doability/goal.json $C/goal.json >> $C/pull.log 2>&1
  for v in old new; do
    mkdir -p $C/$v/shipped $C/$v/staged; cp -a $C/isaac $C/twin $C/$v/shipped/; cp -a $C/twin $C/$v/staged/
    if [ $v = new ]; then export FIX_PYPATH=$HOME/rss/fixes/f7b/bandproto; else unset FIX_PYPATH; fi
    nice -n 5 python3 fixv.py run $C/$v after --reexport --goal $PWD/$C/goal.json > $C/$v.out 2>&1
    rm -rf $C/$v/shipped
  done
  touch $C/done; echo "DONE $sid"
done < "$1"
echo LISTDONE
