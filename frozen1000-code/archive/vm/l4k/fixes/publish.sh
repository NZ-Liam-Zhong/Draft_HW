#!/bin/bash
# publish.sh SID [GOAL]: mirror the staged fix to gs://rss-frozen1000-sync/fixes_staged/SID/
s=$1; d=~/rss/fixes/$s; B=gs://rss-frozen1000-sync/fixes_staged/$s; P=$d/_pub; rm -rf $P; mkdir -p $P/staged_twin $P/results
cp $d/DIFF.patch $d/VERIFY.json $d/FIX.md $P/ 2>/dev/null
cp $d/staged/twin/task.json $d/staged/twin/scene.py $P/staged_twin/ 2>/dev/null
[ -n "$2" ] && cp $2 $P/goal_used.json
for w in before after; do for f in start/measure_start.json level1/level1_result.json reexport.json isaac_check.json; do [ -f $d/$w/$f ] && { mkdir -p $P/results/$w/$(dirname $f); cp $d/$w/$f $P/results/$w/$f; }; done; done
[ -f $d/after/reexport.json ] && cp -r $d/staged/isaac $P/staged_isaac
gcloud storage rsync -r -q $P $B && echo "published $B"
