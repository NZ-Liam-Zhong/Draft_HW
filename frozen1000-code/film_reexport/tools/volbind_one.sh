#!/bin/bash
# volbind_one.sh <sid> <prio>: volbind exporter (c3dacc18 = crease + bindPose, fixer 1zb/f7d deploy 18:56Z "re-export rescaled13 via film pipe l4j")
# re-export through fr_scene.sh on the patched pipe. = crease_one.sh with VOLBIND marker (adds bindpose=<grep -c bindPose>), volbind_failed/, wait_volbind.txt.
# Skips scenes whose fixer goal is paired with the current out/ bundle (tools/wait_volbind.txt). Writes out/<sid>/VOLBIND.
S=$1; P=$2; R=~/rss/film_reexport; T=$R/tools; B=gs://rss-frozen1000-sync/film_reexport
if grep -qxF $S $T/wait_volbind.txt 2>/dev/null; then
  echo "paired goal: held for its fixer $(date -u +%FT%TZ)" | gsutil -q cp - $B/out/$S/VOLBIND; echo "{\"scene\": \"$S\", \"crease\": \"held: paired goal\"}"; exit 0; fi
if grep -qxF $S $T/wait.txt 2>/dev/null; then
  echo "held: waiting_for_fix (tools/wait.txt), not re-exported $(date -u +%FT%TZ) $(hostname)" | gsutil -q cp - $B/out/$S/VOLBIND; echo "{\"scene\": \"$S\", \"waiting_for_fix\": true}"; exit 0; fi
HAD=0
if gsutil -q stat $B/out/$S/ACCEPTED; then HAD=1; gsutil -q -m rm -r $B/out_prev/$S/ 2>/dev/null; gsutil -q -m cp -r $B/out/$S $B/out_prev/ > /dev/null 2>&1; fi
bash $T/fr_scene.sh $S $P | tail -1 > $R/logs/volbind_$S.line 2>&1
if [ -f $R/logs/$S/INFRA ] && ! grep -q "stale base" $R/logs/$S/INFRA; then
  [ $HAD = 1 ] && { gsutil -q -m rm -r $B/out/$S/ 2>/dev/null; gsutil -q -m cp -r "$B/out_prev/$S/*" $B/out/$S/; }
  echo "{\"scene\": \"$S\", \"infra\": true}"; exit 0; fi       # no VOLBIND marker: the fleet retries it
ACC=0; gsutil -q stat $B/out/$S/ACCEPTED && ACC=1
SEATED=$(grep -c 'rss:crease' $R/out/$S/isaac/scene.usda 2>/dev/null); BIND=$(grep -c 'bindPose' $R/out/$S/isaac/scene.usda 2>/dev/null)
if [ $ACC = 0 ] && [ $HAD = 1 ]; then
  gsutil -q -m rsync -r $B/out/$S $B/volbind_failed/$S/ > /dev/null 2>&1
  gsutil -q -m rm -r $B/out/$S/ 2>/dev/null; gsutil -q -m cp -r "$B/out_prev/$S/*" $B/out/$S/; RES="FAIL (previous ACCEPTED restored; failed export in volbind_failed/)"
else RES=$([ $ACC = 1 ] && echo ACCEPTED || echo FAIL); fi
echo "$RES crease_attrs=$SEATED bindpose=$BIND pipe=$(md5sum $R/pipe/rss_isaac_export/usd_export.py | cut -c1-8) shared=$(md5sum ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py | cut -c1-8) $(date -u +%FT%TZ) $(hostname)" | gsutil -q cp - $B/out/$S/VOLBIND
echo "{\"scene\": \"$S\", \"volbind\": \"$RES\", \"crease_attrs\": $SEATED, \"bindpose\": $BIND}"
