#!/bin/bash
# l1_recheck.sh <sid> <priority>: re-run the scene's Level 1 replay (shipped + patched bundle) on evaluator G with the
# pose map given 600 s from the first try (single-run replays before this logged "name_map_error: scene build over
# 240 s, skipped" = degraded names). Recomputes the L1 part of the verdict (l1_recheck.py) and writes out/<sid>/L1G.
S=$1; P=$2; R=~/rss/film_reexport; T=$R/tools; B=gs://rss-frozen1000-sync/film_reexport; W=$R/l1g/$S
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600
SRC=$R/src/$S; rm -rf $W; mkdir -p $W $SRC
[ -f $SRC/twin/scene.py ] || gsutil -q -m cp -r $B/src/$S/isaac $B/src/$S/twin $SRC/ > $W/fetch.log 2>&1
gsutil -q -m cp -r $B/out/$S/isaac $B/out/$S/VERIFY.json $B/out/$S/status.json $W/ >> $W/fetch.log 2>&1
TWIN=$SRC/twin
if grep -q '"base": "fixed: fixes_staged' $W/VERIFY.json; then
  rm -rf $SRC/fixed_twin; mkdir -p $SRC/fixed_twin; cp -r $SRC/twin/. $SRC/fixed_twin/
  gsutil -q -m cp -r "gs://rss-frozen1000-sync/fixes_staged/$S/staged_twin/*" $SRC/fixed_twin/ >> $W/fetch.log 2>&1
  [ -f $SRC/fixed_twin/scene.py ] && TWIN=$SRC/fixed_twin
fi
G=$SRC/goal.json; [ -f $G ] || gsutil -q cp gs://rss-frozen1000-sync/from_gcp/doability_level1/$S/doability/goal.json $G
[ -f $G ] || { echo "{\"scene\": \"$S\", \"l1g\": \"no goal\"}"; exit 0; }
for V in base patched; do BB=$W/isaac; [ $V = base ] && BB=$SRC/isaac
  timeout 2400 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $BB --twin $TWIN --goal $G --out $W/l1_$V > $W/l1_$V.log 2>&1
done
python3 $T/l1_recheck.py $S $W "$(md5sum ~/rss/isaac_doab/doab_eval.py | cut -c1-8)" || exit 1
gsutil -q -m cp -r $W/l1_base $W/l1_patched $B/out/$S/ > /dev/null 2>&1
gsutil -q cp $W/VERIFY.json $W/status.json $B/out/$S/
if grep -q '"accepted": true' $W/status.json; then echo ok | gsutil -q cp - $B/out/$S/ACCEPTED; else gsutil -q rm $B/out/$S/ACCEPTED 2>/dev/null; fi
date -u +%FT%TZ | gsutil -q cp - $B/out/$S/L1G
