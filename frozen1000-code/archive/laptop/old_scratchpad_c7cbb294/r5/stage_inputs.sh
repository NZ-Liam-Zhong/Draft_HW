#!/bin/bash
# stage twin + reference goal (+ film bundle path) for the a1 family under ~/rss/fixes1c/<sid>
cd ~/rss/fixes1c
L1=gs://rss-frozen1000-sync/from_gcp/doability_level1; TG=gs://rss-frozen1000-sync/to_gcp/doability; FB=gs://rss-frozen1000-sync/film_reexport/fixer1b
for s in $(cat a1_ids.txt); do
  mkdir -p $s
  [ -f $s/ref_doab/goal.json ] || gcloud storage rsync -r -q $L1/$s/doability $s/ref_doab >/dev/null 2>&1
  [ -d $s/twin ] || gcloud storage rsync -r -q $TG/$s/twin $s/twin >/dev/null 2>&1
  if [ -d ~/rss/film_reexport/out/$s/isaac ]; then echo ~/rss/film_reexport/out/$s/isaac > $s/BUNDLE
  else [ -d $s/film ] || gcloud storage rsync -r -q $FB/$s $s/film >/dev/null 2>&1; [ -d $s/film/isaac ] && echo $PWD/$s/film/isaac > $s/BUNDLE; fi
  echo "$s goal=$( [ -f $s/ref_doab/goal.json ] && echo y || echo n) twin=$( [ -f $s/twin/task.json ] && echo y || echo n) bundle=$(cat $s/BUNDLE 2>/dev/null)"
done
