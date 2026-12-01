#!/bin/bash
# c7_lane.sh LIST: crease exporter candidate e967b220 (= b55b3531 + 7b crease) real re-export per scene -> f1z/cmp7/<sid>/new.out,
# plus the crease attributes found on the staged scene.usda (crease_attrs.txt). Baseline: deployed exporter (old.out).
cd ~/rss/fixes; B=gs://rss-frozen1000-sync
while read sid; do
  [ -z "$sid" ] && continue
  C=f1z/cmp7/$sid; mkdir -p f1z/cmp7; mkdir $C 2>/dev/null || continue
  gcloud storage cp -r $B/to_gcp/doability/$sid/isaac $B/to_gcp/doability/$sid/twin $C/ > $C/pull.log 2>&1
  gcloud storage cp $B/from_gcp/doability_level1/$sid/doability/goal.json $C/goal.json >> $C/pull.log 2>&1
  for v in old new; do
    mkdir -p $C/$v/shipped $C/$v/staged; cp -a $C/isaac $C/twin $C/$v/shipped/; cp -a $C/twin $C/$v/staged/
    if [ $v = new ]; then export FIX_PYPATH=$HOME/rss/fixes/f1z/proto_crease; else unset FIX_PYPATH; fi
    nice -n 5 python3 fixv.py run $C/$v after --reexport --goal $PWD/$C/goal.json > $C/$v.out 2>&1
    rm -rf $C/$v/shipped
  done
  grep -B30 "rss:crease:yieldAngle" $C/new/staged/isaac/scene.usda | grep -E "def (Mesh|Xform|Scope) |rss:crease" > $C/crease_attrs.txt
  python3 -c "import json;m=json.load(open('$C/new/staged/isaac/manifest.json'));print('counts.creasing_sheets', (m.get('counts') or {}).get('creasing_sheets'))" >> $C/crease_attrs.txt 2>&1
  rm -rf $C/isaac $C/twin; touch $C/done
done < "$1"
