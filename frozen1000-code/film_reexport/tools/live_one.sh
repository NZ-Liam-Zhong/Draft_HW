#!/bin/bash
# live_one.sh <sid> <prio>: ONE re-export per scene on the live exporter (coordinator 23:07Z: usd_export ec82a535 = selfcoll cb476c1d
# + band 77febf09 + wheel/joint friction d4ee9926; deduped list tri2 444 + f7e 21 + f7d 880 + volbind 13 + crease leftovers = 880).
# Marker out/<sid>/LIVE. Order of steps:
#  1 holds: tools/wait_selfcoll.txt (paired fixer goals, never replace their out/), tools/wait.txt (waiting_for_fix) -> LIVE "held: ..."
#  2 busy: an older crease/volbind/selfcoll job still holds its claim without its marker -> exit, no marker (retried)
#  3 base (coordinator 23:05Z rule): an ACCEPTED fixes_staged/<sid> or <sid>__* with staged_twin -> FIX+FILM from that twin (FR_FS_DIR);
#    two or more such dirs -> LIVE "held: multiple staged twin fixes" (coordinator decides the order)
#  4 cosmetic pre-check (only without a staged twin fix, skipped with FR_LIVE_FULL=1): export-only + usd_physdiff vs the released bundle
#    (out/ ACCEPTED, else src/isaac); no physics attribute changed -> LIVE "COSMETIC deferred" (final low-prio batch), no out/ change
#  4a physhash_v1 (tools/physhash.py) of the export identical to the released bundle -> LIVE "SKIP_IDENTICAL" (no L1, no out/ change)
#  5 full fr_scene.sh (rest, roundtrip, isaac_check, bag, L1); previous ACCEPTED out/ kept in out_prev/ and restored if not ACCEPTED
S=$1; P=$2; R=~/rss/film_reexport; T=$R/tools; B=gs://rss-frozen1000-sync/film_reexport; FSB=gs://rss-frozen1000-sync/fixes_staged
# same-host guard (13:12Z): another live_one/livefull_one/fr_one for this sid already running on this VM -> busy (stale-claim takeover raced twice: 91ab, 8b05)
for _p in $(pgrep -f "(live_one|livefull_one|fr_one|fr_scene|fr_one_test|fr_scene_test).sh $S( |$)"); do [ "$_p" = "$$" ] || [ "$_p" = "$PPID" ] && continue; grep -q "^PPid:\s*$$\$" /proc/$_p/status 2>/dev/null && continue; echo "{\"scene\": \"$S\", \"busy\": \"local pid $_p\"}"; exit 0; done
mk() { echo "$1 $(date -u +%FT%TZ) $(hostname)" | gsutil -q cp - $B/out/$S/LIVE; }
# kit guard (08:05Z): a fixer publishes this scene via the kit (claims_kit/<sid>) -> never overwrite its out/ bundle; no marker written
if gsutil -q stat $B/claims_kit/$S 2>/dev/null; then echo "{\"scene\": \"$S\", \"held\": \"kit publish by fixer ($(gsutil cat $B/claims_kit/$S 2>/dev/null))\"}"; exit 0; fi
# livefull guard (10:50Z): a livefull run (l4j or pool) holds this scene -> plain live run must not race it on the same out/
if [ -z "$FR_LIVE_FULL" ] && gsutil -q stat $B/claims_livefull/$S 2>/dev/null; then echo "{\"scene\": \"$S\", \"held\": \"livefull claim ($(gsutil cat $B/claims_livefull/$S 2>/dev/null))\"}"; exit 0; fi
if grep -qxF $S $T/wait_live.txt $T/wait_selfcoll.txt 2>/dev/null; then mk "held: paired goal (tools/wait_live.txt), not re-exported"; echo "{\"scene\": \"$S\", \"live\": \"held: paired goal\"}"; exit 0; fi
if grep -qxF $S $T/wait.txt 2>/dev/null; then mk "held: waiting_for_fix (tools/wait.txt), not re-exported"; echo "{\"scene\": \"$S\", \"waiting_for_fix\": true}"; exit 0; fi
for k in crease:CREASE volbind:VOLBIND selfcoll:SELFCOLL; do c=${k%%:*}; d=${k##*:}
  _t=$(gsutil ls -l $B/claims_$c/$S 2>/dev/null | awk 'NR==1{print $2}'); [ -z "$_t" ] && continue
  _age=$(( ($(date +%s) - $(date -d "$_t" +%s)) / 60 ))   # older superseded jobs run 30-90 min: a claim > 120 min without its marker is dead
  if [ $_age -lt 120 ] && ! gsutil -q stat $B/out/$S/$d 2>/dev/null; then echo "{\"scene\": \"$S\", \"busy\": \"claims_$c ${_age} min\"}"; exit 0; fi; done
gsutil -q stat $B/src/$S/twin/scene.py || { mk "held: no src (film_reexport/src/<sid>/ missing, NAS upload requested)"; echo "{\"scene\": \"$S\", \"live\": \"held: no src\"}"; exit 0; }
TF=""; for d in $(gsutil ls -d "$FSB/${S}*" 2>/dev/null | awk -F/ '{print $(NF-1)}' | sort -u); do
  case "$d" in "$S"|"$S"__*) ;; *) continue;; esac
  gsutil -q stat $FSB/$d/ACCEPTED 2>/dev/null || continue
  gsutil ls $FSB/$d/staged_twin/ 2>/dev/null | grep -q . && TF="$TF $d"; done
TF=$(echo $TF)
if [ "$(echo $TF | wc -w)" -gt 1 ]; then mk "held: multiple staged twin fixes ($TF), base order needs the coordinator"; echo "{\"scene\": \"$S\", \"live\": \"held: multiple staged fixes\"}"; exit 0; fi
[ -n "$TF" ] && export FR_FS_DIR=$TF
# FIX+FILM: L1 runs the fixer's own goal on this bundle (recorded in VERIFY fr_l1_goal / l1_with_fixer_goal)
[ -n "$TF" ] && [ -z "$FR_L1_GOAL" ] && gsutil -q stat $FSB/$TF/goal_used.json && export FR_L1_GOAL=$FSB/$TF/goal_used.json
if [ -z "$TF" ] && [ -z "$FR_LIVE_FULL" ]; then
  bash $T/export_only.sh $S > $R/logs/live_cosm_$S.line 2>&1
  if [ -f $R/cosm/$S/diff.json ]; then
    gsutil -q cp $R/cosm/$S/diff.json $R/cosm/$S/ref.txt $B/cosm/$S/ 2>/dev/null
    [ -f $R/cosm/$S/physhash.json ] && gsutil -q cp $R/cosm/$S/physhash.json $B/cosm/$S/ 2>/dev/null
    # physics-diff skip (coordinator 00:34Z/00:35Z): conservative physhash_v1 identical to the released bundle -> SKIP_IDENTICAL,
    # no L1, no out/ change (5% spot-checked with a real L1 per batch: tools/skip_spotcheck.sh)
    if ! gsutil -q stat $B/tools_dist/SKIP_DISABLED && python3 -c "import json,sys;sys.exit(0 if json.load(open(sys.argv[1])).get('identical') is True else 1)" $R/cosm/$S/physhash.json 2>/dev/null; then
      mk "SKIP_IDENTICAL $(python3 -c "import json,sys;d=json.load(open(sys.argv[1]));print(d['version'],d['new'][:16])" $R/cosm/$S/physhash.json) batch=${FR_BATCH:-ec82a535} pipe=$(md5sum $R/pipe/rss_isaac_export/usd_export.py | cut -c1-8) ref=$(cat $R/cosm/$S/ref.txt | tr ' ' _)"
      rm -rf $R/cosm/$S/isaac; echo "{\"scene\": \"$S\", \"live\": \"skip_identical\"}"; exit 0; fi
    C=$(python3 $T/cosm_class.py $R/cosm/$S/diff.json)
    if [ "${C%% *}" = cosmetic ]; then mk "COSMETIC deferred: $C pipe=$(md5sum $R/pipe/rss_isaac_export/usd_export.py | cut -c1-8) ref=$(cat $R/cosm/$S/ref.txt | tr ' ' _)"
      rm -rf $R/cosm/$S/isaac; echo "{\"scene\": \"$S\", \"live\": \"cosmetic\"}"; exit 0; fi
  fi
  rm -rf $R/cosm/$S/isaac
fi
HAD=0
if gsutil -q stat $B/out/$S/ACCEPTED; then HAD=1; gsutil -q -m rm -r $B/out_prev/$S/ 2>/dev/null; gsutil -q -m cp -r $B/out/$S $B/out_prev/ > /dev/null 2>&1; fi
bash $T/fr_scene.sh $S $P | tail -1 > $R/logs/live_$S.line 2>&1
if [ -f $R/logs/$S/INFRA ] && ! grep -q "stale base" $R/logs/$S/INFRA; then
  [ $HAD = 1 ] && { gsutil -q -m rm -r $B/out/$S/ 2>/dev/null; gsutil -q -m cp -r "$B/out_prev/$S/*" $B/out/$S/; }
  echo "{\"scene\": \"$S\", \"infra\": true}"; exit 0; fi
ACC=0; for _i in 1 2 3; do gsutil -q stat $B/out/$S/ACCEPTED && { ACC=1; break; }; sleep 20; done
if [ $ACC = 0 ] && [ $HAD = 1 ]; then
  gsutil -q -m rsync -r $B/out/$S $B/live_failed/$S/ > /dev/null 2>&1
  gsutil -q -m rm -r $B/out/$S/ 2>/dev/null; gsutil -q -m cp -r "$B/out_prev/$S/*" $B/out/$S/; RES="FAIL (previous ACCEPTED restored; failed export in live_failed/)"
else RES=$([ $ACC = 1 ] && echo ACCEPTED || echo FAIL); fi
U=$R/out/$S/isaac/scene.usda
L="$RES selfcoll=$(grep -c 'physxDeformableBody:selfCollision' $U 2>/dev/null) crease_attrs=$(grep -c 'rss:crease' $U 2>/dev/null) bindpose=$(grep -c bindPose $U 2>/dev/null) friction_effort=$(grep -c 'FrictionEffort' $U 2>/dev/null) base=${TF:-src} pipe=$(md5sum $R/pipe/rss_isaac_export/usd_export.py | cut -c1-8) shared=$(md5sum ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py | cut -c1-8)"
mk "$L"
if [ "$RES" = ACCEPTED ]; then for q in crease:CREASE volbind:VOLBIND selfcoll:SELFCOLL; do
  grep -q "^$S\b" $T/q_${q%%:*}.txt 2>/dev/null && echo "$L $(date -u +%FT%TZ) $(hostname) (via live_one)" | gsutil -q cp - $B/out/$S/${q##*:}; done; fi
echo "{\"scene\": \"$S\", \"live\": \"$RES\", \"base\": \"${TF:-src}\"}"
