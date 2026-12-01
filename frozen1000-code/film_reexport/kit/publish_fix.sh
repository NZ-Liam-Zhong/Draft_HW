#!/bin/bash
# publish_fix.sh SID TWIN_DIR GOAL_JSON BASE   (kit v8 03:5xZ: refuses kit/fleet usd_export mismatch; v3: BASE mandatory = fixes_staged dir or released:<scene.py md5>)   -- film "fixer publish kit" (film agent @ l4j, coordinator 00:34Z)
# ONE export per fix: exports TWIN_DIR with the pinned film pipe (kit tarball = live usd_export + film soft_contact patch),
# runs the same film gates as the film fleet (rest, roundtrip, isaac_check, bag test, fallback ladder) with L1 on GOAL_JSON,
# and ONLY if ACCEPTED and L1 on the new bundle PASSES writes film_reexport/out/<sid>/ {isaac/, l1_*/, VERIFY.json, status.json, ACCEPTED (UTC)}.
#   BASE = fixes_staged dir name the fix is staged as (e.g. <sid>__tri2) or 'released:<scene.py md5>'; default fixes_staged/<sid> if it exists.
#   env KIT_START=<local dir> : the fix changes the twin's START state: the isaac_pack --start output dir (start_poses.json +
#                       goal.json or start_film.json + the <bag>_points.npy it names; never a *_GATE_FAILED output). It is written into
#                       the fresh export before every gate (tools/fr_apply_start.py, the evaluator's own writers); the gate then also
#                       requires start_change_applied and isaac_check strict_ok; VERIFY.start_change records the md5 of every start file.
#   env KIT_POOL_BAND=<n> : pool priority band of the posted job (default 4; v9)
#   env KIT_DRY=1     : run everything, stop before out/ (result stays in film_reexport/verify_kit/<sid>/run_<RUN>/)
#   env FR_EXPORT_MOD=<hook> FR_FILMRES_EDGE=.. FR_FILMRES_MATCH=.. : exporter hook (tools/hooks/<hook>.py), passed to pool jobs too (v6)
#   env PUBLISH_PAIRED_OK="<who agreed, when>" : needed when the scene is on the paired-goal hold list (tools_dist/wait_live.txt);
#                       without it the kit refuses (an out/ bundle another goal is paired with is never replaced silently)
# Needs the fleet runtime (~/rss/isaac, ~/rss/robosimstudio, ~/rss/rss_real2sim_pipeline, ~/rss/isaac_doab) and the scene's film src
# in film_reexport/src/<sid>/ (shipped isaac baseline). Writes only under ~/rss/fixkit/<sid>_<UTC>/ locally. One Isaac run (~30-60 min).
# Exit 0 published (or dry ACCEPTED), 1 gates/L1 failed (nothing published), 2 usage/input, 3 refused (held/busy/no src), 4 infra.
set -u
S=${1:?sid}; TW=${2:?twin_dir}; GJ=${3:?goal_json}; BASE=${4:-}
G=gs://rss-frozen1000-sync; B=$G/film_reexport; K=$B/kit; FS=$G/fixes_staged
RUN=${KIT_RUN:-$(date -u +%Y%m%dT%H%M%SZ)}; PREL=rss/fixkit/${S}_$RUN; [ -n "${KIT_POOL_JOB:-}" ] && PREL=rss/pool/$KIT_POOL_JOB/kit
P=$HOME/$PREL; W=$P/work; R=$W/film_reexport; H=$(hostname)
[ -n "${KIT_POOL_JOB:-}" ] && rm -rf $P  # pool job: re-runnable from scratch after Spot preemption
mkdir -p $P; exec > >(tee -a $P/kit.log) 2>&1
if [ -n "${KIT_POOL_JOB:-}" ]; then  # pool mode, runner side: write jobpool/out/film/<job>/RESULT.md (Result: self)
  pool_fin() { RCX=$?; sleep 2; PO=$G/jobpool/out/film/$KIT_POOL_JOB; ST=FAILED; [ $RCX = 0 ] && ST=DONE
    { echo "# $KIT_POOL_JOB $ST"; echo "kit pool publish sid $S host $H rc $RCX end $(date -u +%FT%TZ) (rc: 0 published/dry-accepted, 1 gates/L1 failed, 2 input, 3 refused, 4 infra)"
      grep -a '^RESULT\|^REFUSED\|^ERROR' $P/kit.log | tail -3; } > $P/RESULT.md
    gsutil -q cp $P/kit.log $PO/kit.log; [ -f $P/run.out ] && gsutil -q cp $P/run.out $PO/run.out; gsutil -q cp $P/RESULT.md $PO/RESULT.md; }
  trap pool_fin EXIT; fi
echo "publish_fix $S start $RUN $H twin=$TW goal=$GJ base=${BASE:-auto} dry=${KIT_DRY:-0} start_change=${KIT_START:-none}"
if [ -n "${KIT_START:-}" ]; then [ -d "$KIT_START" ] && { [ -f "$KIT_START/start_poses.json" ] || [ -f "$KIT_START/goal.json" ] || [ -f "$KIT_START/start_film.json" ]; } \
  || { echo "ERROR: KIT_START=$KIT_START is not an isaac_pack --start output dir (start_poses.json / goal.json / start_film.json)"; exit 2; }
  ls "$KIT_START" | grep -q GATE_FAILED && { echo "ERROR: KIT_START holds a *_GATE_FAILED output; only a gate-passing start can be published"; exit 2; }; fi
[ -f "$TW/scene.py" ] || { echo "ERROR: $TW/scene.py missing"; exit 2; }
TW=$(cd "$TW" && pwd); GJ=$(cd "$(dirname "$GJ")" && pwd)/$(basename "$GJ")
[ -f "$GJ" ] && python3 -c "import json,sys;json.load(open(sys.argv[1]))" "$GJ" || { echo "ERROR: goal $GJ missing or not JSON"; exit 2; }
for f in ~/rss/isaac/bin/python ~/rss/robosimstudio/.venv/bin/python ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py ~/rss/isaac_doab/level1.py; do
  [ -e $f ] || { echo "ERROR: runtime missing $f"; exit 4; }; done
gsutil -q stat $B/src/$S/UPLOADED || { echo "REFUSED: no film src $B/src/$S/ (shipped baseline); ask film/coordinator for the NAS upload"; exit 3; }
# base (mandatory since kit v3, 2026-11-15 07:4xZ): fixes_staged dir for a twin-changing fix, released:<scene.py md5> for a pure re-export
TWM=$(md5sum < "$TW/scene.py" | cut -c1-32)
[ -n "$BASE" ] || { echo "REFUSED: 4th argument missing. Twin-changing fix -> pass its fixes_staged dir (e.g. ${S}__tri2); pure re-export of the released twin -> pass released:<scene.py md5>"; exit 2; }
mkdir -p $P/base && gsutil -q -m cp -r $B/src/$S/twin $P/base/ >/dev/null 2>&1 && [ -f $P/base/twin/scene.py ] || { echo "ERROR: cannot fetch base twin $B/src/$S/twin"; exit 4; }
# unified DIFF.patch twin/ -> staged_twin/ (release format 05:33Z); binary files are listed, not diffed
mkpatch() { # $1 base twin dir, $2 fixed twin dir, $3 out patch; prints changed files to $3.files
  : > "$3"; : > "$3.files"
  for f in $( { (cd "$1" && find . -type f ! -path '*/__pycache__/*' ! -name '*.pyc'); (cd "$2" && find . -type f ! -path '*/__pycache__/*' ! -name '*.pyc'); } | sed 's#^\./##' | sort -u); do
    a="$1/$f"; b="$2/$f"; cmp -s "$a" "$b" && continue
    [ "$f" = twin_info.json ] && continue  # generated cache (abs asset paths, build timings, key_sha1): rebuilt by the pipeline, not part of the fix
    echo "$f" >> "$3.files"
    if { [ -s "$a" ] && ! grep -qI '' "$a"; } || { [ -s "$b" ] && ! grep -qI '' "$b"; }; then echo "# binary: $f" >> "$3.files"; continue; fi
    if [ ! -f "$a" ]; then diff -u --label /dev/null --label "staged_twin/$f" /dev/null "$b" >> "$3"
    elif [ ! -f "$b" ]; then diff -u --label "twin/$f" --label /dev/null "$a" /dev/null >> "$3"
    else diff -u --label "twin/$f" --label "staged_twin/$f" "$a" "$b" >> "$3"; fi
  done; }
mkpatch $P/base/twin "$TW" $P/DIFF.patch
NCH=$(grep -vc '^# binary' $P/DIFF.patch.files)
case "$BASE" in
  released:*) RM=${BASE#released:}; FSD=""
    [ "$TWM" = "$RM" ] || { echo "REFUSED: released:$RM but TWIN_DIR/scene.py is $TWM -> this is a twin-changing fix: stage it and pass its fixes_staged dir"; exit 2; }
    [ -z "${KIT_START:-}" ] || { echo "REFUSED: KIT_START changes the twin's start state -> stage the fix and pass its fixes_staged dir, not released:"; exit 2; }
    [ "$(md5sum < $P/base/twin/scene.py | cut -c1-32)" = "$RM" ] && [ "$NCH" = 0 ] || echo "NOTE: film src twin differs from TWIN_DIR (files: $(tr '\n' ' ' < $P/DIFF.patch.files)); publishing TWIN_DIR as the released twin $RM";;
  *) gsutil -q stat $FS/$BASE/ACCEPTED || { echo "ERROR: fixes_staged/$BASE has no ACCEPTED"; exit 2; }; FSD=$BASE
    case "$BASE" in $S|${S}__*) ;; *) echo "ERROR: fixes_staged dir $BASE is not for $S"; exit 2;; esac
    [ "$NCH" != 0 ] || [ -n "${KIT_START:-}" ] || echo "NOTE: TWIN_DIR equals the film src twin (no twin change); staging $FSD gets an empty DIFF.patch"
    # the published twin must BE the staged fix: staged_twin/ (if present) or the staging's DIFF.patch applied to the base twin
    if gsutil -q stat $FS/$FSD/staged_twin/scene.py; then mkdir -p $P/staged && gsutil -q -m cp -r $FS/$FSD/staged_twin $P/staged/ >/dev/null 2>&1
      mkpatch $P/staged/staged_twin "$TW" $P/staged.cmp; [ -s $P/staged.cmp.files ] && { echo "REFUSED: TWIN_DIR differs from fixes_staged/$FSD/staged_twin/ in: $(tr '\n' ' ' < $P/staged.cmp.files) -> publish the staged twin (or restage)"; exit 2; }
    elif gsutil -q stat $FS/$FSD/DIFF.patch; then gsutil -q cp $FS/$FSD/DIFF.patch $P/DIFF.patch.staged; rm -rf $P/applied; cp -r $P/base/twin $P/applied
      if (cd $P/applied && patch -s -p1 --dry-run < $P/DIFF.patch.staged >/dev/null 2>&1 && patch -s -p1 < $P/DIFF.patch.staged >/dev/null 2>&1); then
        mkpatch $P/applied "$TW" $P/applied.cmp; [ -s $P/applied.cmp.files ] && { echo "REFUSED: TWIN_DIR != base twin + fixes_staged/$FSD/DIFF.patch (differs in: $(tr '\n' ' ' < $P/applied.cmp.files))"; exit 2; }
      else echo "NOTE: fixes_staged/$FSD/DIFF.patch does not apply to the film src twin (old format?); it is replaced by the generated unified patch (old kept as DIFF.patch.prev_kit_$RUN)"; fi
    fi;;
esac
echo "base=$BASE twin scene.py=$TWM changed files: $(tr '\n' ' ' < $P/DIFF.patch.files)"
[ "${KIT_CHECK_ONLY:-0}" = 1 ] && { echo "RESULT CHECK_OK: inputs/base accepted (nothing run); generated patch $P/DIFF.patch"; exit 0; }
# paired-goal hold
gsutil -q cp $B/tools_dist/wait_live.txt $P/wait_live.txt 2>/dev/null
if grep -qxF $S $P/wait_live.txt 2>/dev/null && [ -z "${PUBLISH_PAIRED_OK:-}" ] && [ "${KIT_DRY:-0}" != 1 ]; then
  echo "REFUSED: $S is on the paired-goal hold list (film_reexport/tools_dist/wait_live.txt). Get the paired goal's fixer to agree, then rerun with PUBLISH_PAIRED_OK='<who, when>'"; exit 3; fi
# claim (one publisher per scene; claims older than 3 h are taken over)
CL=$B/claims_kit/$S
up_inputs() { # inputs to the bucket (provenance + what the run fetches): $IN/{twin/, goal_used.json, goal .npy files, start/}
  gsutil -q -m cp -r "$TW" $IN/ >/dev/null 2>&1; TWB=$(basename "$TW"); [ "$TWB" = twin ] || { gsutil -q -m cp -r "$IN/$TWB/*" $IN/twin/ >/dev/null 2>&1 && gsutil -q -m rm -r $IN/$TWB >/dev/null 2>&1; }
  gsutil -q cp "$GJ" $IN/goal_used.json
  # files the goal references (deformable_points[*].file, relative to the goal's dir) go beside it, else L1 cannot apply the shapes
  for f in $(python3 -c "import json,sys;g=json.load(open(sys.argv[1]));print(' '.join(sorted({v['file'] for v in (g.get('deformable_points') or {}).values() if isinstance(v,dict) and v.get('file')})))" "$GJ"); do
    [ -f "$(dirname "$GJ")/$f" ] || { echo "ERROR: goal references $f but $(dirname "$GJ")/$f is missing"; return 2; }
    gsutil -q cp "$(dirname "$GJ")/$f" $IN/$f; done
  gsutil -q stat $IN/twin/scene.py || { echo "ERROR: twin upload failed"; return 4; }
  if [ -n "${KIT_START:-}" ]; then gsutil -q -m cp -r "$KIT_START/*" $IN/start/ >/dev/null 2>&1; gsutil -q stat $IN/start/$(ls "$KIT_START" | head -1) || { echo "ERROR: start upload failed"; return 4; }; fi
  return 0; }
IN=$B/kit_inputs/$S/$RUN
# v8 (coordinator 03:41Z): FLEET PAIRING. The kit pipe must be built on the LIVE fleet usd_export (latest deploy-ledger entry).
# Checked when posting (caller), at run start, and again right before publish / dry-accept (a deploy can land mid-run: ef6fe8df 03:19Z).
LEDGER=$G/deploy/ledger
fleet_ue() { gsutil ls "$LEDGER/*_rss_real2sim_pipeline__rss_isaac_export__usd_export.py.json" 2>/dev/null | sort | tail -1 | xargs -r gsutil cat 2>/dev/null \
  | python3 -c 'import json,sys;print(json.load(sys.stdin)["new"][:8])' 2>/dev/null; }
pair_check() { # $1 kit MANIFEST file, $2 stage label, $3=nohost: skip this host's shared copy (pool caller). rc 0 ok, 3 mismatch, 4 unreadable
  local F KS HS; F=$(fleet_ue); [ -n "$F" ] || { PAIRMSG="ERROR: cannot read the fleet usd_export from the deploy ledger ($LEDGER)"; return 4; }
  KS=$(awk '$1=="shared_usd_export"{print substr($2,1,8)}' "$1"); HS=$(md5sum < ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py | cut -c1-8)
  PAIRMSG="fleet pairing ($2): fleet usd_export $F (ledger), kit built on ${KS:-?}, this host's shared usd_export $HS"
  [ "$KS" = "$F" ] || { PAIRMSG="REFUSED: kit/fleet pipe mismatch, $PAIRMSG -> kit/LATEST is not yet rebuilt on the live exporter (or a deploy landed mid-run); rerun once kit/LATEST is built on $F"; return 3; }
  [ "${3:-}" = nohost ] || [ "$HS" = "$F" ] || { PAIRMSG="REFUSED: host not synced to the fleet exporter, $PAIRMSG -> run on a synced host"; return 3; }
  return 0; }
# POOL MODE (KIT_POOL=1, caller side): all input checks above ran here; now upload the inputs, hold the scene's kit claim
# ('kitpool:<job>') and post ONE 'Runner: bash' job that runs THIS script (pinned by md5) on a pool host with the same
# args/env -> same export + gates + L1, same out/ + VERIFY + staging record. Result: jobpool/out/film/<job>/RESULT.md + kit.log.
if [ "${KIT_POOL:-0}" = 1 ] && [ -z "${KIT_POOL_JOB:-}" ]; then
  SELF=$(readlink -f "$0"); PFM=$(md5sum < "$SELF" | cut -c1-32)
  read KN0 KM0 < <(gsutil cat $K/LATEST) && gsutil -q cp $K/MANIFEST_$KM0.txt $P/ || { echo "ERROR: kit LATEST/MANIFEST unreadable"; exit 4; }
  pair_check $P/MANIFEST_$KM0.txt post nohost || { RCP=$?; echo "$PAIRMSG"; exit $RCP; }; echo "$PAIRMSG"
  gsutil -q stat $K/publish_fix_$PFM.sh || gsutil -q cp "$SELF" $K/publish_fix_$PFM.sh || { echo "ERROR: cannot upload kit script"; exit 4; }
  J=kitpool_$(echo $S | tail -c 25 | tr -c 'A-Za-z0-9_\n-' _)_$RUN; Q=$G/jobpool/queue/${KIT_POOL_BAND:-4}_film_$J.md
  if ! echo "kitpool:$J queued $RUN $H" | gsutil -q -h x-goog-if-generation-match:0 cp - $CL 2>/dev/null; then
    TS=$(gsutil ls -l $CL | awk 'NR==1{print $2}'); AGE=$(( ($(date +%s)-$(date -d "$TS" +%s))/60 ))
    [ $AGE -ge 180 ] || { echo "REFUSED: busy, $(gsutil cat $CL) (${AGE} min)"; exit 3; }
    echo "kitpool:$J queued $RUN $H" | gsutil -q cp - $CL; fi
  up_inputs || { RCU=$?; gsutil -q rm $CL; exit $RCU; }
  JD='~/rss/pool/'$J; ENVS="KIT_POOL_JOB=$J KIT_RUN=$RUN"
  [ -n "${KIT_DRY:-}" ] && ENVS="$ENVS KIT_DRY=$(printf %q "$KIT_DRY")"
  [ -n "${PUBLISH_PAIRED_OK:-}" ] && ENVS="$ENVS PUBLISH_PAIRED_OK=$(printf %q "$PUBLISH_PAIRED_OK")"
  [ -n "${KIT_START:-}" ] && ENVS="$ENVS KIT_START=$JD/in/start"
  for v in $(compgen -e | grep -E '^FR_(EXPORT_MOD|FILMRES_[A-Z_]+)$'); do ENVS="$ENVS $v=$(printf %q "${!v}")"; done  # exporter hook passthrough (v6)
  cat <<JOB | gsutil -q cp - $Q || { gsutil -q rm $CL; echo "ERROR: job post failed"; exit 4; }
# Job $J (owner: film agent @ rss-fix-l4j; posted by $(whoami)@$H via kit publish_fix.sh KIT_POOL=1)
Runner: bash
Result: self
Timeout: 360
Purpose: kit FIX+FILM publish of ONE scene $S (base $BASE): pinned kit export + film gates + L1 with the fixer goal; out/ only on PASS.
Est.: 1 Isaac slot (>= 6 GB GPU free), 30-180 min, ~2 cores, ~3 GB disk. Re-runnable from scratch after preemption.
Paths: writes only under ~/rss/pool/$J/; reads the live runtime (~/rss/isaac, ~/rss/robosimstudio, ~/rss/rss_real2sim_pipeline, ~/rss/isaac_doab) read-only.
Inputs: $IN/ (twin/, goal_used.json + goal files, start/). Script: $K/publish_fix_$PFM.sh (md5-checked). Kit tarball = $K/LATEST at run time (md5-checked, recorded in VERIFY).
## Setup
mkdir -p $JD/in
gsutil -q -m cp -r '$IN/*' $JD/in/
gsutil -q cp $K/publish_fix_$PFM.sh $JD/publish_fix.sh
cd $JD && echo "$PFM  publish_fix.sh" | md5sum -c -
## Run
cd $JD && env $ENVS bash $JD/publish_fix.sh $S $JD/in/twin $JD/in/goal_used.json $BASE
## Output
Written by the script itself: jobpool/out/film/$J/RESULT.md (first line '# $J DONE|FAILED'), kit.log, run.out.
On PASS: film_reexport/out/$S/ + staging record (as a local kit run). DRY: film_reexport/verify_kit/$S/run_$RUN/. Gate evidence: film_reexport/verify_kit/$S/run_$RUN/.
JOB
  echo "RESULT POOL_POSTED: job $Q (inputs $IN/, claim $CL). Watch gs://rss-frozen1000-sync/jobpool/out/film/$J/RESULT.md"; exit 0; fi
if ! echo "kit:$RUN $H" | gsutil -q -h x-goog-if-generation-match:0 cp - $CL 2>/dev/null; then
  OWN=$(gsutil cat $CL 2>/dev/null)
  case "$OWN" in "kitpool:${KIT_POOL_JOB:-none} "*|"kit:$RUN "*) echo "taking over own claim ($OWN)";; *)
  TS=$(gsutil ls -l $CL | awk 'NR==1{print $2}'); AGE=$(( ($(date +%s)-$(date -d "$TS" +%s))/60 ))
  [ $AGE -ge 180 ] || { echo "REFUSED: busy, $(gsutil cat $CL) (${AGE} min)"; exit 3; }
  ;; esac
  for i in 1 2 3; do echo "kit:$RUN $H" | gsutil -q cp - $CL && [ "$(gsutil cat $CL 2>/dev/null)" = "kit:$RUN $H" ] && break; sleep 5; done; fi
MYCL="kit:$RUN $H"
# v7: release/publish only while the claim is still ours (a >3 h takeover by another run must survive this run's exit)
# v9 (2026-11-16): our own pool post's claim text ('kitpool:<this job> ...') also counts as ours (the takeover write can be killed on a runner)
mine() { [ "$1" = "$MYCL" ] && return 0; case "$1" in "kitpool:${KIT_POOL_JOB:-none} "*) [ -n "${KIT_POOL_JOB:-}" ];; *) return 1;; esac; }
owns() { mine "$(gsutil cat $CL 2>/dev/null)"; }
rel() { local L; L=$(gsutil ls -a $CL 2>/dev/null | tail -1); [ -n "$L" ] || return 0
  if mine "$(gsutil cat "$L" 2>/dev/null)"; then gsutil -q rm "$L" 2>/dev/null; else echo "claim $CL now held by '$(gsutil cat $CL 2>/dev/null)' (taken over), left in place"; fi; }
# kit (pinned pipe tarball, md5 checked)
read KN KM < <(gsutil cat $K/LATEST) || { rel; echo "ERROR: kit LATEST unreadable"; exit 4; }
gsutil -q cp $K/$KN $K/MANIFEST_$KM.txt $P/ && [ "$(md5sum $P/$KN | cut -d' ' -f1)" = "$KM" ] || { rel; echo "ERROR: kit fetch/md5 failed"; exit 4; }
pair_check $P/MANIFEST_$KM.txt start || { RCP=$?; rel; echo "$PAIRMSG"; exit $RCP; }; echo "$PAIRMSG"
mkdir -p $W && tar -C $W -xzf $P/$KN || { rel; echo "ERROR: untar"; exit 4; }
grep -rl '/rss/film_reexport' $R/tools $R/pipe | xargs -r sed -i "s#/rss/film_reexport#/$PREL/work/film_reexport#g"
# v7: per-run evidence dir verify_kit/<sid>/run_<RUN>/ (concurrent/obsolete runs of one sid cannot wipe or mix each other's gate results)
grep -rl 'verify_test/' $R/tools | xargs -r sed -i -e "s#verify_test/\\\$S#verify_kit/\\\$S/run_$RUN#g" -e 's#verify_test/#verify_kit/#g'
mkdir -p $R/logs $R/out $R/src
up_inputs || { RCU=$?; rel; exit $RCU; }
export FR_TWIN_URL=$IN/twin FR_L1_GOAL=$IN/goal_used.json; [ -n "$FSD" ] && export FR_FS_DIR=$FSD
if [ -n "${KIT_START:-}" ]; then export FR_START_DIR=$IN/start; echo "start change: $IN/start/ ($(cd "$KIT_START" && md5sum * | tr '\n' ' '))"; fi
grep -q FR_START_DIR $R/tools/fr_one_test.sh || { [ -z "${KIT_START:-}" ] || { rel; echo "ERROR: kit $KM has no start-change support; KIT LATEST is too old"; exit 4; }; }
SHU=$(md5sum ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py | cut -d' ' -f1)
echo "kit $KN ($KM) pipe $(md5sum $R/pipe/rss_isaac_export/usd_export.py | cut -c1-8), live shared usd_export $SHU (kit built on $(awk '$1=="shared_usd_export"{print $2}' $P/MANIFEST_$KM.txt))"
cd $R && bash tools/fr_scene_test.sh $S 1 > $P/run.out 2>&1; RC=$?; tail -c 600 $P/run.out; echo
V=$B/verify_kit/$S/run_$RUN
gsutil -q stat $V/ACCEPTED || { rel; echo "RESULT FAIL rc=$RC: gates not ACCEPTED, nothing published. Evidence: $V/status.json, $P/run.out, $R/logs/$S/"; exit 1; }
gsutil -q cp $V/VERIFY.json $P/VERIFY.json; gsutil -q cp $V/isaac/scene.usda $P/scene.usda
L1R=$R/out/$S/l1_patched/level1_result.json; [ -f $L1R ] || { gsutil -q cp $V/l1_patched/level1_result.json $P/level1_result.json; L1R=$P/level1_result.json; }
L1T=$(date -u -r $L1R +%FT%TZ 2>/dev/null)
python3 - $P/VERIFY.json "$S" "$FSD" "$BASE" "$IN" "$(md5sum < "$GJ" | cut -c1-32)" "$(md5sum < $P/scene.usda | cut -c1-32)" "$KN" "$KM" "$H" "$L1R" "$L1T" "$GJ" "$TWM" "$P/DIFF.patch" <<'PY' || { rel; echo "RESULT FAIL: L1 on the new bundle did not pass, nothing published (see $V/)"; exit 1; }
import json, sys, datetime, hashlib, os
f, s, fsd, base, inp, gm, um, kn, km, host = sys.argv[1:11]; d = json.load(open(f))
l1 = (d.get("level1") or {}).get("reexport") or {}
if l1.get("pass") is not True: print("L1 reexport:", l1); sys.exit(1)
if os.environ.get("KIT_START") and not (d.get("start_change") or {}).get("applied"): print("start change not applied:", d.get("start_change")); sys.exit(1)
md5 = lambda p: hashlib.md5(open(os.path.expanduser(p), "rb").read()).hexdigest() if os.path.exists(os.path.expanduser(p)) else None
d["fr_l1_goal"] = {"path": f"{inp}/goal_used.json", "md5": gm}
d["l1_with_fixer_goal"] = {"goal_md5": gm, "bundle_scene_usda_md5": um, "result": d.get("level1")}
d["bundle_scene_usda_md5"] = um
d["base_fixes_staged_dir"] = fsd or None
if base.startswith("released:"): d["base_released_scene_md5"] = base.split(":", 1)[1]
d["fix_plus_film_of"] = fsd or base or "twin"
d["kit"] = {"name": kn, "md5": km, "host": host, "inputs": inp, "script": "film_reexport/kit/publish_fix.sh"}
d["graders_live_md5"] = {"level1": md5("~/rss/isaac_doab/level1.py"), "doab_eval": md5("~/rss/isaac_doab/doab_eval.py"),
                         "twin_info": md5("~/rss/isaac_doab/twin_info.py"),
                         "shared_usd_export": md5("~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py"),
                         "isaac_check": md5("~/rss/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py")}
l1r, l1t, gj, twm, dp = sys.argv[11:16]
r = json.load(open(l1r)) if os.path.exists(l1r) else {}
if r.get("pass") is not True or r.get("stable") is not True: print("level1_result.json pass/stable not true:", r.get("pass"), r.get("stable")); sys.exit(1)
gd = os.path.dirname(os.path.abspath(gj)); g = json.load(open(gj))
gfiles = {"goal_used.json": md5(gj)}
for v in (g.get("deformable_points") or {}).values():
    if isinstance(v, dict) and v.get("file"): gfiles[v["file"]] = md5(os.path.join(gd, v["file"]))
ck = r.get("checks") or []
d["verdict"] = "PASS"   # the kit publishes only on L1 PASS (+stable) on this bundle; L2-ONLY verdicts are not published by the kit
d["scene_usda_md5"] = um
d["level1"]["release"] = {"run_utc": l1t or None, "bundle_scene_usda_md5": um, "goal_md5": gm, "goal_files_md5": gfiles,
    "pass": True, "stable": True, "checks_pass": r.get("checks_pass"), "checks": f"{sum(1 for c in ck if c.get('pass'))}/{len(ck)}",
    "deformable_goal_ok": r.get("deformable_goal_ok"), "joint_breaks": r.get("joint_breaks"), "unmeasurable": r.get("unmeasurable"),
    "result_file": "l1_patched/level1_result.json",
    "graders_md5": d["graders_live_md5"]}
d["twin_scene_py_md5"] = twm
d["diff_patch_md5"] = md5(dp); d["diff_patch_changed_files"] = [x.strip() for x in open(dp + ".files") if x.strip()]
d["release_record"] = {k: d.get(k) for k in ("verdict", "scene_usda_md5", "base_fixes_staged_dir", "base_released_scene_md5", "twin_scene_py_md5", "diff_patch_md5")}
d["release_record"]["level1"] = d["level1"]["release"]
d["published_to_out_utc"] = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
json.dump(d, open(f, "w"), indent=1); print("L1 reexport", l1)
PY
pair_check $P/MANIFEST_$KM.txt publish || { RCP=$?; rel; echo "$PAIRMSG; nothing published (bundle in $V/)"; exit $RCP; }; echo "$PAIRMSG"
python3 -c "import json,sys;f=sys.argv[1];d=json.load(open(f));d.setdefault('kit',{})['fleet_pairing']=sys.argv[2];json.dump(d,open(f,'w'),indent=1)" $P/VERIFY.json "$PAIRMSG"
if [ "${KIT_DRY:-0}" = 1 ]; then gsutil -q cp $P/VERIFY.json $V/VERIFY.json; gsutil -q cp $P/DIFF.patch $V/DIFF.patch; rel; echo "RESULT DRY_ACCEPTED: not published; bundle + VERIFY in $V/"; exit 0; fi
UM=$(md5sum < $P/scene.usda | cut -c1-32)
owns || { echo "REFUSED: kit claim $CL is no longer this run's ($(gsutil cat $CL 2>/dev/null)); nothing published (bundle in $V/)"; exit 3; }
if gsutil -q stat $B/out/$S/VERIFY.json; then gsutil -q -m rm -r $B/out_prev/$S/ 2>/dev/null; gsutil -q -m cp -r $B/out/$S $B/out_prev/ >/dev/null 2>&1; fi
gsutil -q -m rm -r $B/out/$S/ 2>/dev/null
# v10: copy only the parts this run has (a run without a base L1 has no l1_base/: the old fixed list made gsutil fail -> rc 4 with out/ half-written)
CPL=(); for x in isaac l1_base l1_patched status.json; do gsutil -q ls "$V/$x" >/dev/null 2>&1 && CPL+=("$V/$x"); done
gsutil -q -m cp -r "${CPL[@]}" $B/out/$S/ >/dev/null 2>&1 && gsutil -q cp $P/VERIFY.json $B/out/$S/VERIFY.json \
  || { gsutil -q -m rm -r $B/out/$S/ 2>/dev/null; gsutil -q stat $B/out_prev/$S/VERIFY.json && gsutil -q -m cp -r $B/out_prev/$S $B/out/ >/dev/null 2>&1; rel
         echo "ERROR: copy to out/ failed (previous bundle restored from out_prev/$S into out/)"; exit 4; }
SCM=$(python3 -c "import json,sys;print((json.load(open(sys.argv[1])).get('start_change') or {}).get('start_md5') or '')" $P/VERIFY.json)
echo "ACCEPTED $(date -u +%FT%TZ) FIX+FILM via kit $KM from ${FSD:-${BASE:-twin}}${SCM:+, start_change isaac_pack_start $SCM}, scene.usda $UM, L1 goal $(md5sum < "$GJ" | cut -c1-32) PASS, host $H${KIT_POOL_JOB:+ pool job $KIT_POOL_JOB}" | gsutil -q cp - $B/out/$S/ACCEPTED
echo "ACCEPTED FIX+FILM (kit $KM, ${FSD:-${BASE:-twin}}) scene_usda=$UM $(date -u +%FT%TZ) $H" | gsutil -q cp - $B/out/$S/LIVE
# staging: complete release record + generated unified DIFF.patch (old files kept as *.prev_kit_<UTC>)
if [ -n "$FSD" ]; then SV=$FS/$FSD
  gsutil -q cp $SV/VERIFY.json $P/staging_VERIFY.json 2>/dev/null && gsutil -q cp $P/staging_VERIFY.json $SV/VERIFY.json.prev_kit_$RUN || echo '{}' > $P/staging_VERIFY.json
  python3 - $P/staging_VERIFY.json $P/VERIFY.json "$S" "$B/out/$S/" <<'PY2' && gsutil -q cp $P/staging_VERIFY.json $SV/VERIFY.json || echo "WARNING: staging VERIFY.json update failed ($SV)"
import json, sys
sp, vp, s, out = sys.argv[1:5]; st = json.load(open(sp)); v = json.load(open(vp))
pre = {k: st[k] for k in ("verdict", "scene_usda_md5", "level1", "base_fixes_staged_dir") if k in st}
if pre: st.setdefault("pre_kit_values", []).append(pre)
st.setdefault("scene", s)
st.update({"verdict": v["verdict"], "goal_md5": v["fr_l1_goal"]["md5"], "scene_usda_md5": v["scene_usda_md5"], "base_fixes_staged_dir": v["base_fixes_staged_dir"],
           "level1": v["level1"]["release"], "film_bundle": out, "film_bundle_verify": out + "VERIFY.json",
           "fr_l1_goal": v["fr_l1_goal"], "diff_patch_md5": v["diff_patch_md5"], "twin_scene_py_md5": v["twin_scene_py_md5"],
           "kit": v["kit"], "published_to_out_utc": v["published_to_out_utc"]})
if v.get("start_change"): st["start_change"] = v["start_change"]
json.dump(st, open(sp, "w"), indent=1)
PY2
  if gsutil -q stat $SV/DIFF.patch; then gsutil -q cp $SV/DIFF.patch $P/DIFF.patch.old; cmp -s $P/DIFF.patch.old $P/DIFF.patch || { gsutil -q cp $P/DIFF.patch.old $SV/DIFF.patch.prev_kit_$RUN; gsutil -q cp $P/DIFF.patch $SV/DIFF.patch; }
  else gsutil -q cp $P/DIFF.patch $SV/DIFF.patch; fi
  # binary changes cannot travel in a unified diff: make sure the staging carries the full fixed twin
  grep -q '^# binary' $P/DIFF.patch.files && ! gsutil -q stat $SV/staged_twin/scene.py && { gsutil -q -m cp -r "$TW/*" $SV/staged_twin/ >/dev/null 2>&1; echo "staging $SV: staged_twin/ uploaded (binary changes: $(grep '^# binary' $P/DIFF.patch.files | cut -c11- | tr '\n' ' '))"; }
  gsutil -q cp $P/DIFF.patch $B/out/$S/DIFF.patch
  # pair route: the staging must carry the run's L1 result on this bundle (+ goal-file md5s) at results/after/level1/
  python3 -c "import json,sys;v=json.load(open(sys.argv[1]));r=v['level1']['release'];json.dump({'scene':sys.argv[2],'bundle_scene_usda_md5':r['bundle_scene_usda_md5'],'goal_md5':r['goal_md5'],'goal_files_md5':r['goal_files_md5'],'run_utc':r['run_utc'],'level1_result_md5':sys.argv[4],'film_bundle':sys.argv[3]},open(sys.argv[5],'w'),indent=1)" \
    $P/VERIFY.json "$S" "$B/out/$S/" "$(md5sum < $L1R | cut -c1-32)" $P/goal_files_md5.json
  LA=$SV/results/after/level1
  gsutil -q stat $LA/level1_result.json && gsutil -q cp $LA/level1_result.json $LA/level1_result.json.prev_kit_$RUN
  gsutil -q cp $L1R $LA/level1_result.json && gsutil -q cp $P/goal_files_md5.json $LA/goal_files_md5.json \
    && echo "staging $SV: results/after/level1/level1_result.json ($(md5sum < $L1R | cut -c1-8)) + goal_files_md5.json written" \
    || echo "WARNING: staging results/after/level1 upload failed ($LA)"
  echo "staging $SV: VERIFY.json release record + DIFF.patch ($(md5sum < $P/DIFF.patch | cut -c1-8)) written"
fi
rel; echo "RESULT PUBLISHED $B/out/$S/ scene.usda $UM"
