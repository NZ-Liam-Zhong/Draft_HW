#!/bin/bash
# t6_lane.sh LIST: tape->stick comparison. Per scene: old = deployed exporter (b55b3531), new = FIX_PYPATH f1z/proto_tape (5e041afc =
# b55b3531 + 7b's _tape_stick). fixv run --reexport + measure_start + L1 each -> f1z/cmp6/<sid>/{old,new}.out. Claim by mkdir.
cd ~/rss/fixes; B=gs://rss-frozen1000-sync
while read sid; do
  [ -z "$sid" ] && continue
  C=f1z/cmp6/$sid; mkdir -p f1z/cmp6; mkdir $C 2>/dev/null || continue
  gcloud storage cp -r $B/to_gcp/doability/$sid/isaac $B/to_gcp/doability/$sid/twin $C/ > $C/pull.log 2>&1
  gcloud storage cp $B/from_gcp/doability_level1/$sid/doability/goal.json $C/goal.json >> $C/pull.log 2>&1
  for v in old new; do
    mkdir -p $C/$v/shipped $C/$v/staged; cp -a $C/isaac $C/twin $C/$v/shipped/; cp -a $C/twin $C/$v/staged/
    if [ $v = new ]; then export FIX_PYPATH=$HOME/rss/fixes/f1z/proto_tape; else unset FIX_PYPATH; fi
    nice -n 5 python3 fixv.py run $C/$v after --reexport --goal $PWD/$C/goal.json > $C/$v.out 2>&1
    rm -rf $C/$v/shipped
  done
  rm -rf $C/isaac $C/twin; touch $C/done
done < "$1"
