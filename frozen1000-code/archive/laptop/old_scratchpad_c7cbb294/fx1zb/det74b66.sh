#!/bin/bash
# det74b66.sh TAG [PYPATH]: fresh re-export + L1 of 74b66 (fixv run --reexport), same as z4_lane.sh.
# TAG base_a/base_b: deployed exporter 01271686 (no FIX_PYPATH). TAG clamp_b: f1z/proto_clamp (bc00902d).
# Question: does the deployed exporter itself give run-to-run differences that flip 74b66 stability?
cd ~/rss/fixes; B=gs://rss-frozen1000-sync; sid=egoinfinity__Video_74b66f021ad0; C=f1z/det74b66/$1; mkdir -p $C
gcloud storage cp -r $B/to_gcp/doability/$sid/isaac $B/to_gcp/doability/$sid/twin $C/ > $C/pull.log 2>&1
gcloud storage cp $B/from_gcp/doability_level1/$sid/doability/goal.json $C/goal.json >> $C/pull.log 2>&1
v=r; mkdir -p $C/$v/shipped $C/$v/staged; cp -a $C/isaac $C/twin $C/$v/shipped/; cp -a $C/twin $C/$v/staged/
if [ -n "$2" ]; then export FIX_PYPATH=$2; else unset FIX_PYPATH; fi
nice -n 5 python3 fixv.py run $C/$v after --reexport --goal $PWD/$C/goal.json > $C/$v.out 2>&1
rm -rf $C/$v/shipped $C/isaac $C/twin; touch $C/done
