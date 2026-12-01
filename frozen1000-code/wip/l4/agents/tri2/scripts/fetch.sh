#!/bin/bash
# fetch.sh <nas_base>: bundle + twin + last L1 doability into runs/<base>
B=$1; D=~/rss/agents/tri2/runs/$B; mkdir -p $D; cd $D || exit 1
G=gs://rss-frozen1000-sync
[ -f isaac/scene.usda ] || gsutil -m -q cp -r $G/to_gcp/doability/$B/isaac . 
[ -f twin/task.json ] || gsutil -m -q cp -r $G/to_gcp/doability/$B/twin .
[ -d prev ] || { mkdir -p prev; gsutil -m -q cp -r $G/from_gcp/doability_level1/$B/doability prev/ ; }
echo "$B $(du -sh . | cut -f1)"
