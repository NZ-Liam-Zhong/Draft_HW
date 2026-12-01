#!/bin/bash
# z4_lane.sh LIST: clamp candidate (f1z/proto_clamp = screw candidate + 6b joint-limit clamp) per scene -> f1z/cmp4/<sid>/new4.out
# base = the screw candidate's result (l4g f1j/cmp2/<sid>/new2.out). Claim by mkdir.
cd ~/rss/fixes; B=gs://rss-frozen1000-sync
while read sid; do
  [ -z "$sid" ] && continue
  C=f1z/cmp4/$sid; mkdir -p f1z/cmp4; mkdir $C 2>/dev/null || continue
  gcloud storage cp -r $B/to_gcp/doability/$sid/isaac $B/to_gcp/doability/$sid/twin $C/ > $C/pull.log 2>&1
  gcloud storage cp $B/from_gcp/doability_level1/$sid/doability/goal.json $C/goal.json >> $C/pull.log 2>&1
  v=new4; mkdir -p $C/$v/shipped $C/$v/staged; cp -a $C/isaac $C/twin $C/$v/shipped/; cp -a $C/twin $C/$v/staged/
  export FIX_PYPATH=$HOME/rss/fixes/f1z/proto_clamp
  nice -n 5 python3 fixv.py run $C/$v after --reexport --goal $PWD/$C/goal.json > $C/$v.out 2>&1
  rm -rf $C/$v/shipped $C/isaac $C/twin
  touch $C/done
done < "$1"
