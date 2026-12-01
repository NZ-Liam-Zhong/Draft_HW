#!/bin/bash
# spring5.sh TAG PYPATH: GX011187 re-export with PYPATH (fixv run --reexport) + button test.
# TAG clamp: f1z/proto_clamp bc00902d (expect sag FAIL). TAG spring: f1z/proto_spring b55b3531 = clamp + spring rebased (expect PASS).
cd ~/rss/fixes; B=gs://rss-frozen1000-sync; sid=egoinfinity__GX011187_3a3f68cfc2e6; C=f1z/cmp5/$1; mkdir -p $C
gcloud storage cp -r $B/to_gcp/doability/$sid/isaac $B/to_gcp/doability/$sid/twin $C/ > $C/pull.log 2>&1
gcloud storage cp $B/from_gcp/doability_level1/$sid/doability/goal.json $C/goal.json >> $C/pull.log 2>&1
v=r; mkdir -p $C/$v/shipped $C/$v/staged; cp -a $C/isaac $C/twin $C/$v/shipped/; cp -a $C/twin $C/$v/staged/
export FIX_PYPATH=$2
nice -n 5 python3 fixv.py run $C/$v after --reexport --goal $PWD/$C/goal.json > $C/$v.out 2>&1
rm -rf $C/$v/shipped $C/isaac $C/twin
export OMNI_KIT_ACCEPT_EULA=YES
timeout 900 nice -n 5 ~/rss/isaac/bin/python ~/rss/fixes/f1z/spring_button_test.py --bundle $C/$v/staged/isaac --joints minute_button,start_button > $C/button.log 2>&1
echo "$1 $(grep -h SPRING_BUTTON_TEST $C/button.log || tail -3 $C/button.log)" > $C/button.txt; touch $C/done
