#!/bin/bash
# asdoab.sh SID VERDICT_LINE [GOAL]: upload the staged fixed scene as a dq-style bundle + its fixed Level 1 record
s=$1; v=$2; g=$3; d=~/rss/fixes/$s; P=$d/_asdoab; rm -rf $P; mkdir -p $P/level1
cp -r $d/staged/twin $P/twin; cp -r $d/staged/isaac $P/isaac; [ -f $d/shipped/status.json ] && cp $d/shipped/status.json $P/
rm -f $P/twin/twin_info.json
{ echo "$v"; echo; echo "Fixed scene (staged, accepted 2026-11-12): see gs://rss-frozen1000-sync/fixes_staged/$s/FIX.md and VERIFY.json."; } > $P/level1/DOABILITY_L1.md
[ -n "$g" ] && cp $g $P/level1/goal.json
[ -f $d/after/level1/level1_result.json ] && mkdir -p $P/level1/level1 && cp $d/after/level1/level1_result.json $P/level1/level1/
gcloud storage rsync -r -q $P gs://rss-frozen1000-sync/fixes_staged/$s/as_doability >/dev/null 2>&1 && echo "uploaded $s"
