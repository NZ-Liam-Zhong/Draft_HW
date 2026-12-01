#!/bin/bash
# fetch context for one scene into work/<sid>/
S=$1; W=/home/test/rss/agents/tri3/work/$S; mkdir -p $W; cd $W
B=gs://rss-frozen1000-sync
gsutil -q -m cp -r $B/from_gcp/doability_level1/$S/doability/DOABILITY_L1.md $B/from_gcp/doability_level1/$S/doability/goal.json $B/from_gcp/doability_level1/$S/doability/level1/level1_result.json . 2>/dev/null
mkdir -p out; gsutil -q -m cp $B/film_reexport/out/$S/{ACCEPTED,LIVE,VERIFY.json,status.json} out/ 2>/dev/null
gsutil -q cp $B/film_reexport/src/$S/twin/task.json src_task.json 2>/dev/null
ls
