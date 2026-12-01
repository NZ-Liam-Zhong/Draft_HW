#!/bin/bash
# selfcoll_one.sh <sid> <prio>: self-collision exporter (usd_export cb476c1d, tri2/1zb deploy 22:23Z, coordinator 22:25Z "re-export 444") re-export
# through fr_scene.sh on the current patched pipe (b04f5cc6). = crease_one.sh with SELFCOLL marker (selfcoll=grep -c physxDeformableBody:selfCollision), selfcoll_failed/,
# wait_selfcoll.txt. On ACCEPTED it also writes CREASE/VOLBIND "(via selfcoll_one)" for sids in q_crease/q_volbind (cb476c1d contains both). Keeps the previous ACCEPTED out/ bundle in out_prev/ and puts it back if the new export is not ACCEPTED.
# Skips scenes whose fixer goal is paired with the current out/ bundle (tools/wait_selfcoll.txt). Writes out/<sid>/SELFCOLL.
S=$1; P=$2; R=~/rss/film_reexport; T=$R/tools; B=gs://rss-frozen1000-sync/film_reexport
if grep -qxF $S $T/wait_selfcoll.txt 2>/dev/null; then
  echo "paired goal: held for its fixer $(date -u +%FT%TZ)" | gsutil -q cp - $B/out/$S/SELFCOLL; echo "{\"scene\": \"$S\", \"crease\": \"held: paired goal\"}"; exit 0; fi
if grep -qxF $S $T/wait.txt 2>/dev/null; then
  echo "held: waiting_for_fix (tools/wait.txt), not re-exported $(date -u +%FT%TZ) $(hostname)" | gsutil -q cp - $B/out/$S/SELFCOLL; echo "{\"scene\": \"$S\", \"waiting_for_fix\": true}"; exit 0; fi
# a crease/volbind job (l4j fleet or pool) still exporting this scene: no SELFCOLL marker, the fleet retries it later
for k in crease:CREASE volbind:VOLBIND; do c=${k%%:*}; d=${k##*:}
  if gsutil -q stat $B/claims_$c/$S 2>/dev/null && ! gsutil -q stat $B/out/$S/$d 2>/dev/null; then
    echo "{\"scene\": \"$S\", \"busy\": \"claims_$c\"}"; exit 0; fi; done
HAD=0
if gsutil -q stat $B/out/$S/ACCEPTED; then HAD=1; gsutil -q -m rm -r $B/out_prev/$S/ 2>/dev/null; gsutil -q -m cp -r $B/out/$S $B/out_prev/ > /dev/null 2>&1; fi
bash $T/fr_scene.sh $S $P | tail -1 > $R/logs/selfcoll_$S.line 2>&1
if [ -f $R/logs/$S/INFRA ] && ! grep -q "stale base" $R/logs/$S/INFRA; then
  [ $HAD = 1 ] && { gsutil -q -m rm -r $B/out/$S/ 2>/dev/null; gsutil -q -m cp -r "$B/out_prev/$S/*" $B/out/$S/; }
  echo "{\"scene\": \"$S\", \"infra\": true}"; exit 0; fi       # no SCREW marker: the fleet retries it
ACC=0; gsutil -q stat $B/out/$S/ACCEPTED && ACC=1
SEATED=$(grep -c 'rss:crease' $R/out/$S/isaac/scene.usda 2>/dev/null)
if [ $ACC = 0 ] && [ $HAD = 1 ]; then
  gsutil -q -m rsync -r $B/out/$S $B/selfcoll_failed/$S/ > /dev/null 2>&1
  gsutil -q -m rm -r $B/out/$S/ 2>/dev/null; gsutil -q -m cp -r "$B/out_prev/$S/*" $B/out/$S/; RES="FAIL (previous ACCEPTED restored; failed export in selfcoll_failed/)"
else RES=$([ $ACC = 1 ] && echo ACCEPTED || echo FAIL); fi
SC=$(grep -c 'physxDeformableBody:selfCollision' $R/out/$S/isaac/scene.usda 2>/dev/null); BIND=$(grep -c 'bindPose' $R/out/$S/isaac/scene.usda 2>/dev/null)
L="$RES selfcoll=$SC crease_attrs=$SEATED bindpose=$BIND pipe=$(md5sum $R/pipe/rss_isaac_export/usd_export.py | cut -c1-8) shared=$(md5sum ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py | cut -c1-8) $(date -u +%FT%TZ) $(hostname)"
echo "$L" | gsutil -q cp - $B/out/$S/SELFCOLL
if [ "$RES" = ACCEPTED ]; then
  grep -q "^$S\b" $T/q_crease.txt 2>/dev/null && echo "$L (via selfcoll_one)" | gsutil -q cp - $B/out/$S/CREASE
  grep -q "^$S\b" $T/q_volbind.txt 2>/dev/null && echo "$L (via selfcoll_one)" | gsutil -q cp - $B/out/$S/VOLBIND
fi
echo "{\"scene\": \"$S\", \"selfcoll\": \"$RES\", \"selfcoll_attrs\": $SC, \"crease_attrs\": $SEATED}"
