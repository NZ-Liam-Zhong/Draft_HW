#!/bin/bash
# fixer1n: stage pack inputs on l4h fixes1g (ref goal, twin, ACCEPTED out/ bundle)
cd ~/rss/fixes1g
L1=gs://rss-frozen1000-sync/from_gcp/doability_level1; TG=gs://rss-frozen1000-sync/to_gcp/doability; OUT=gs://rss-frozen1000-sync/film_reexport/out
for s in "$@"; do
  mkdir -p $s
  [ -f $s/ref_doab/goal.json ] || gcloud storage rsync -r -q $L1/$s/doability $s/ref_doab >/dev/null 2>&1
  [ -d $s/twin ] || gcloud storage rsync -r -q $TG/$s/twin $s/twin >/dev/null 2>&1
  [ -f $s/acc_bundle/isaac/scene.usda ] || { mkdir -p $s/acc_bundle; gcloud storage rsync -r -q $OUT/$s/isaac $s/acc_bundle/isaac >/dev/null 2>&1; }
  echo "PREP $s goal=$( [ -f $s/ref_doab/goal.json ] && echo y || echo n) twin=$( [ -f $s/twin/task.json ] && echo y || echo n) bundle=$( [ -f $s/acc_bundle/isaac/scene.usda ] && md5sum $s/acc_bundle/isaac/scene.usda | cut -c1-8 || echo n) staged=$(gcloud storage ls gs://rss-frozen1000-sync/fixes_staged/$s/ >/dev/null 2>&1 && echo EXISTS || echo no)"
done
