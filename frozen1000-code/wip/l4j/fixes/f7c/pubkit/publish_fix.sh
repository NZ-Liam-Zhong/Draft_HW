#!/bin/bash
# publish_fix.sh SID TWIN_DIR GOAL_JSON [BASE]   -- film "fixer publish kit" (film agent @ l4j, coordinator 00:34Z)
# ONE export per fix: exports TWIN_DIR with the pinned film pipe (kit tarball = live usd_export + film soft_contact patch),
# runs the same film gates as the film fleet (rest, roundtrip, isaac_check, bag test, fallback ladder) with L1 on GOAL_JSON,
# and ONLY if ACCEPTED and L1 on the new bundle PASSES writes film_reexport/out/<sid>/ {isaac/, l1_*/, VERIFY.json, status.json, ACCEPTED (UTC)}.
#   BASE = fixes_staged dir name the fix is staged as (e.g. <sid>__tri2) or 'released:<scene.py md5>'; default fixes_staged/<sid> if it exists.
#   env KIT_DRY=1     : run everything, stop before out/ (result stays in film_reexport/verify_kit/<sid>/)
#   env PUBLISH_PAIRED_OK="<who agreed, when>" : needed when the scene is on the paired-goal hold list (tools_dist/wait_live.txt);
#                       without it the kit refuses (an out/ bundle another goal is paired with is never replaced silently)
# Needs the fleet runtime (~/rss/isaac, ~/rss/robosimstudio, ~/rss/rss_real2sim_pipeline, ~/rss/isaac_doab) and the scene's film src
# in film_reexport/src/<sid>/ (shipped isaac baseline). Writes only under ~/rss/fixkit/<sid>_<UTC>/ locally. One Isaac run (~30-60 min).
# Exit 0 published (or dry ACCEPTED), 1 gates/L1 failed (nothing published), 2 usage/input, 3 refused (held/busy/no src), 4 infra.
set -u
S=${1:?sid}; TW=${2:?twin_dir}; GJ=${3:?goal_json}; BASE=${4:-}
G=gs://rss-frozen1000-sync; B=$G/film_reexport; K=$B/kit; FS=$G/fixes_staged
RUN=$(date -u +%Y%m%dT%H%M%SZ); P=$HOME/rss/fixkit/${S}_$RUN; W=$P/work; R=$W/film_reexport; H=$(hostname)
mkdir -p $P; exec > >(tee -a $P/kit.log) 2>&1
echo "publish_fix $S start $RUN $H twin=$TW goal=$GJ base=${BASE:-auto} dry=${KIT_DRY:-0}"
[ -f "$TW/scene.py" ] || { echo "ERROR: $TW/scene.py missing"; exit 2; }
[ -f "$GJ" ] && python3 -c "import json,sys;json.load(open(sys.argv[1]))" "$GJ" || { echo "ERROR: goal $GJ missing or not JSON"; exit 2; }
for f in ~/rss/isaac/bin/python ~/rss/robosimstudio/.venv/bin/python ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py ~/rss/isaac_doab/level1.py; do
  [ -e $f ] || { echo "ERROR: runtime missing $f"; exit 4; }; done
gsutil -q stat $B/src/$S/UPLOADED || { echo "REFUSED: no film src $B/src/$S/ (shipped baseline); ask film/coordinator for the NAS upload"; exit 3; }
# base
if [ -z "$BASE" ] && gsutil -q stat $FS/$S/ACCEPTED 2>/dev/null; then BASE=$S; fi
case "$BASE" in released:*|"") FSD="";; *) gsutil -q stat $FS/$BASE/ACCEPTED || { echo "ERROR: fixes_staged/$BASE has no ACCEPTED"; exit 2; }; FSD=$BASE;; esac
# paired-goal hold
gsutil -q cp $B/tools_dist/wait_live.txt $P/wait_live.txt 2>/dev/null
if grep -qxF $S $P/wait_live.txt 2>/dev/null && [ -z "${PUBLISH_PAIRED_OK:-}" ] && [ "${KIT_DRY:-0}" != 1 ]; then
  echo "REFUSED: $S is on the paired-goal hold list (film_reexport/tools_dist/wait_live.txt). Get the paired goal's fixer to agree, then rerun with PUBLISH_PAIRED_OK='<who, when>'"; exit 3; fi
# claim (one publisher per scene; claims older than 3 h are taken over)
CL=$B/claims_kit/$S
if ! echo "kit:$RUN $H" | gsutil -q -h x-goog-if-generation-match:0 cp - $CL 2>/dev/null; then
  TS=$(gsutil ls -l $CL | awk 'NR==1{print $2}'); AGE=$(( ($(date +%s)-$(date -d "$TS" +%s))/60 ))
  [ $AGE -ge 180 ] || { echo "REFUSED: busy, $(gsutil cat $CL) (${AGE} min)"; exit 3; }
  echo "kit:$RUN $H" | gsutil -q cp - $CL; fi
rel() { gsutil -q rm $CL 2>/dev/null; }
# kit (pinned pipe tarball, md5 checked)
read KN KM < <(gsutil cat $K/LATEST) || { rel; echo "ERROR: kit LATEST unreadable"; exit 4; }
gsutil -q cp $K/$KN $K/MANIFEST_$KM.txt $P/ && [ "$(md5sum $P/$KN | cut -d' ' -f1)" = "$KM" ] || { rel; echo "ERROR: kit fetch/md5 failed"; exit 4; }
mkdir -p $W && tar -C $W -xzf $P/$KN || { rel; echo "ERROR: untar"; exit 4; }
grep -rl '/rss/film_reexport' $R/tools $R/pipe | xargs -r sed -i "s#/rss/film_reexport#/rss/fixkit/${S}_$RUN/work/film_reexport#g"
grep -rl 'verify_test/' $R/tools | xargs -r sed -i 's#verify_test/#verify_kit/#g'
mkdir -p $R/logs $R/out $R/src
# inputs to the bucket (provenance + what the run fetches)
IN=$B/kit_inputs/$S/$RUN
gsutil -q -m cp -r "$TW" $IN/ >/dev/null 2>&1; TWB=$(basename "$TW"); [ "$TWB" = twin ] || { gsutil -q -m cp -r "$IN/$TWB/*" $IN/twin/ >/dev/null 2>&1 && gsutil -q -m rm -r $IN/$TWB >/dev/null 2>&1; }
gsutil -q cp "$GJ" $IN/goal_used.json
# files the goal references (deformable_points[*].file, relative to the goal's dir) go beside it, else L1 cannot apply the shapes
for f in $(python3 -c "import json,sys;g=json.load(open(sys.argv[1]));print(' '.join(sorted({v['file'] for v in (g.get('deformable_points') or {}).values() if isinstance(v,dict) and v.get('file')})))" "$GJ"); do
  [ -f "$(dirname "$GJ")/$f" ] || { rel; echo "ERROR: goal references $f but $(dirname "$GJ")/$f is missing"; exit 2; }
  gsutil -q cp "$(dirname "$GJ")/$f" $IN/$f; done
gsutil -q stat $IN/twin/scene.py || { rel; echo "ERROR: twin upload failed"; exit 4; }
export FR_TWIN_URL=$IN/twin FR_L1_GOAL=$IN/goal_used.json; [ -n "$FSD" ] && export FR_FS_DIR=$FSD
SHU=$(md5sum ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py | cut -d' ' -f1)
echo "kit $KN ($KM) pipe $(md5sum $R/pipe/rss_isaac_export/usd_export.py | cut -c1-8), live shared usd_export $SHU (kit built on $(awk '$1=="shared_usd_export"{print $2}' $P/MANIFEST_$KM.txt))"
cd $R && bash tools/fr_scene_test.sh $S 1 > $P/run.out 2>&1; RC=$?; tail -c 600 $P/run.out; echo
V=$B/verify_kit/$S
gsutil -q stat $V/ACCEPTED || { rel; echo "RESULT FAIL rc=$RC: gates not ACCEPTED, nothing published. Evidence: $V/status.json, $P/run.out, $R/logs/$S/"; exit 1; }
gsutil -q cp $V/VERIFY.json $P/VERIFY.json; gsutil -q cp $V/isaac/scene.usda $P/scene.usda
python3 - $P/VERIFY.json "$S" "$FSD" "$BASE" "$IN" "$(md5sum < "$GJ" | cut -c1-32)" "$(md5sum < $P/scene.usda | cut -c1-32)" "$KN" "$KM" "$H" <<'PY' || { rel; echo "RESULT FAIL: L1 on the new bundle did not pass, nothing published (see $V/)"; exit 1; }
import json, sys, datetime, hashlib, os
f, s, fsd, base, inp, gm, um, kn, km, host = sys.argv[1:11]; d = json.load(open(f))
l1 = (d.get("level1") or {}).get("reexport") or {}
if l1.get("pass") is not True: print("L1 reexport:", l1); sys.exit(1)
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
d["published_to_out_utc"] = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
json.dump(d, open(f, "w"), indent=1); print("L1 reexport", l1)
PY
if [ "${KIT_DRY:-0}" = 1 ]; then gsutil -q cp $P/VERIFY.json $V/VERIFY.json; rel; echo "RESULT DRY_ACCEPTED: not published; bundle + VERIFY in $V/"; exit 0; fi
UM=$(md5sum < $P/scene.usda | cut -c1-32)
if gsutil -q stat $B/out/$S/VERIFY.json; then gsutil -q -m rm -r $B/out_prev/$S/ 2>/dev/null; gsutil -q -m cp -r $B/out/$S $B/out_prev/ >/dev/null 2>&1; fi
gsutil -q -m rm -r $B/out/$S/ 2>/dev/null
gsutil -q -m cp -r "$V/isaac" "$V/l1_base" "$V/l1_patched" "$V/status.json" $B/out/$S/ >/dev/null 2>&1 && gsutil -q cp $P/VERIFY.json $B/out/$S/VERIFY.json \
  || { rel; echo "ERROR: copy to out/ failed (previous bundle in out_prev/$S)"; exit 4; }
echo "ACCEPTED $(date -u +%FT%TZ) FIX+FILM via kit $KM from ${FSD:-${BASE:-twin}}, scene.usda $UM, L1 goal $(md5sum < "$GJ" | cut -c1-32) PASS, host $H" | gsutil -q cp - $B/out/$S/ACCEPTED
echo "ACCEPTED FIX+FILM (kit $KM, ${FSD:-${BASE:-twin}}) scene_usda=$UM $(date -u +%FT%TZ) $H" | gsutil -q cp - $B/out/$S/LIVE
rel; echo "RESULT PUBLISHED $B/out/$S/ scene.usda $UM"
