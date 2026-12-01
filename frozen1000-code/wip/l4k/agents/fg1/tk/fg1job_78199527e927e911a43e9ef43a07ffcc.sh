#!/bin/bash
# fg1 film-goal dev job (bash runner). Modes l1|pack|start|settle; env BUNDLE_URL=<gs tgz of isaac/> skips the export; settle: PRE_GOAL_URL=<gs dir with pregoal.json + npy>. Usage: bash fg1job.sh <jobid> <sid> <pkg_md5> <mode l1|pack> <twin_url> <goal_url> [cfg_url|-] [nl1] [ENV=VAL ...]
# Exports <twin_url> with the pinned pkg6 film pipe (kit 67b29ec7 pipe, usd_export faeb6dd5 = 68b518aa + fx7c film material),
# exactly like the film kit (per_scene_overrides env, bag-family flat rest bend, settle FR_SETTLE or 100) -> isaac_check ->
#   l1  : level1 (live) x nl1 with <goal_url>
#   start: isaac_pack --start (cfg extra_items) -> start_poses.json + start film points (re-drape of pre-packed start bags)
#   pack: isaac_pack (31400aa0, carried) on <goal_url> [+cfg] -> goal.json + its level1, then level1 x nl1 on the packed goal
# Uploads RESULT.md + out.tgz (logs, results, packed goal files) + bundle.tgz (isaac/) to jobpool/out/fg1/<jobid>/.
# Writes ONLY under ~/rss/pool/fg1_<jobid>/. Reads live ~/rss/isaac, ~/rss/robosimstudio, ~/rss/isaac_doab (md5s recorded, never modified).
JOB=$1; SID=$2; MD5=$3; MODE=$4; TU=$5; GU=$6; CU=${7:--}; NL=${8:-1}; shift 8 2>/dev/null || shift $#
B=gs://rss-frozen1000-sync; O=$B/jobpool/out/fg1/$JOB
J=$HOME/rss/pool/fg1_$JOB; mkdir -p $J; find $J -mindepth 1 -maxdepth 1 ! -name fg1job.sh -exec rm -rf {} +; cd $J || exit 0; T0=$(date +%s); exec > $J/job.log 2>&1
fin() { st=$1; shift; { echo "# $JOB $st"; echo "host $(hostname) sid $SID mode $MODE pkg $MD5 nl1 $NL env '$ENVS' twin $TU goal $GU cfg $CU runtime $(( ($(date +%s)-T0)/60 )) min"; echo "$@"; [ -f toolkit_md5.txt ] && sed 's/^/md5 /' toolkit_md5.txt; [ -f summary.txt ] && cat summary.txt; } > RESULT.md
  tar czf out.tgz job.log RESULT.md summary.txt toolkit_md5.txt run/*.log run/goal* run/*.json run/isaac/manifest.json run/isaac/isaac_check.json run/l1_*/level1_result.json run/pack/*.json run/pack/*.npy run/pack/*.log run/pack/level1/level1_result.json 2>/dev/null
  [ -f run/isaac/scene.usda ] && tar czf bundle.tgz -C run isaac && gsutil -q cp bundle.tgz $O/bundle.tgz
  gsutil -q cp out.tgz $O/out.tgz; gsutil -q cp RESULT.md $O/RESULT.md; exit 0; }
ENVS="$*"
for _t in 1 2 3 4; do gsutil -q cp $B/jobpool/inputs/fg1/fg1pkg_$MD5.tgz pkg.tgz && break; sleep 20; done; [ -f pkg.tgz ] || fin FAILED "fetch pkg failed"
[ "$(md5sum pkg.tgz | cut -d' ' -f1)" = "$MD5" ] || fin FAILED "pkg md5 mismatch"
tar xzf pkg.tgz && rm pkg.tgz || fin FAILED "untar failed"
for p in $HOME/rss/isaac/bin/python $HOME/rss/robosimstudio/.venv/bin/python $HOME/rss/isaac_doab/level1.py; do [ -e $p ] || fin FAILED "missing runtime $p"; done
md5sum $HOME/rss/isaac_doab/level1.py $HOME/rss/isaac_doab/doab_eval.py $HOME/rss/isaac_doab/twin_info.py pipe/rss_isaac_export/usd_export.py pipe/rss_isaac_export/isaac_check.py isaac_pack.py > toolkit_md5.txt
# twin_url = <full twin>[+<overlay dir>] : a staged_twin holds only the files the fix changed -> overlay on the full twin (as the kit does)
TB=${TU%%+*}; TO=""; [ "$TB" != "$TU" ] && TO=${TU#*+}
mkdir -p src/twin run; _ok=0; for _t in 1 2 3; do if [ $_t = 1 ]; then gsutil -q -m cp -r "$TB/*" src/twin/ && _ok=1; else gsutil -q cp -r "$TB/*" src/twin/ && _ok=1; fi; [ $_ok = 1 ] && break; echo "twin fetch try $_t failed"; sleep 20; done; [ $_ok = 1 ] || fin FAILED "twin fetch failed (3 tries)"
if [ -n "$TO" ]; then _ok=0; for _t in 1 2 3; do _ok=1; for _f in $(gsutil ls "$TO/**"); do _r=${_f#$TO/}; mkdir -p "src/twin/$(dirname "$_r")"; gsutil -q cp "$_f" "src/twin/$_r" || { _ok=0; break; }; done; [ $_ok = 1 ] && break; sleep 15; done; [ $_ok = 1 ] || fin FAILED "overlay fetch failed"; echo "overlay: $(gsutil ls "$TO/**" | wc -l) files"; fi
for j in src/twin/assets/*.json; do [ -f "$j" ] && grep -q '/twins/' "$j" && sed -i -E "s#\"/[^\"]*/twins/[^/\"]*/#\"$J/src/twin/#g" "$j"; done
mkdir -p src/goal; _ok=0; for _t in 1 2 3; do bash goal_fetch.sh "$GU" src/goal/goal.json && { _ok=1; break; }; echo "goal fetch try $_t failed"; sleep 20; done; [ $_ok = 1 ] || fin FAILED "goal fetch failed (3 tries)"
[ "$CU" != "-" ] && { for _t in 1 2 3; do gsutil -q cp "$CU" src/cfg.json && break; sleep 20; done; [ -f src/cfg.json ] || fin FAILED "cfg fetch failed"; }
[ -f src/twin/scene.py ] || fin FAILED "twin has no scene.py"
while IFS=$'\t' read -r _s _kv _why; do [ "$_s" = "$SID" ] && for _x in $_kv; do export "$_x"; done; done < per_scene_overrides.tsv
for kv in "$@"; do export "$kv"; done
[ -z "$RSS_FR_REST_BEND" ] && [ "$(python3 bag_family.py src/twin)" = yes ] && export RSS_FR_REST_BEND=flat
ENVS="$(env | grep -E '^(RSS_SOFT|RSS_FR_REST_BEND|RSS_SUPERDEX|FR_SETTLE)' | tr '\n' ' ')"
[ -n "$DOAB_REQ" ] && ! grep -q "^$DOAB_REQ .*doab_eval.py" toolkit_md5.txt && fin FAILED "doab_eval on $(hostname) is not $DOAB_REQ (live grader required)"
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600
PY=$HOME/rss/isaac/bin/python
if [ -n "$BUNDLE_URL" ]; then for _t in 1 2 3; do gsutil -q cp "$BUNDLE_URL" bun.tgz && break; sleep 20; done; [ -f bun.tgz ] || fin FAILED "bundle fetch failed"; tar xzf bun.tgz -C run && rm bun.tgz; [ -d run/isaac ] || fin FAILED "bundle tgz has no isaac/"; echo "bundle from $BUNDLE_URL (export skipped)"; else
(cd $HOME/rss/robosimstudio && PYTHONPATH=$J/pipe:$J/hooks:$HOME/rss/robosimstudio timeout 2400 .venv/bin/python -m rss_isaac_export $J/src/twin --out $J/run/isaac --settle ${FR_SETTLE:-100} ${RSS_FR_REST_BEND:+--cloth-rest-bend $RSS_FR_REST_BEND} > $J/run/export.log 2>&1); echo "export rc=$?"
fi
[ -f run/isaac/scene.usda ] || fin FAILED "export failed (run/export.log)"
timeout 1500 $PY pipe/rss_isaac_export/isaac_check.py $J/run/isaac --gpu 0 > run/check.log 2>&1; echo "check rc=$?"
G=$J/src/goal/goal.json
if [ "$MODE" = settle ]; then
  [ -n "$PRE_GOAL_URL" ] && { mkdir -p src/pregoal; for _t in 1 2 3; do gsutil -q cp "$PRE_GOAL_URL/*" src/pregoal/ && break; sleep 20; done; [ -f src/pregoal/pregoal.json ] || fin FAILED "pre-goal fetch failed"; }
  # whole-start settle (settle_start.py): cfg = rest-pairs JSON [[film, rigid|null], ...] (film back to its rest shape first)
  timeout 3000 $PY settle_start.py --bundle $J/run/isaac --twin $J/src/twin --out $J/run/pack --doab $HOME/rss/isaac_doab --min-s ${SETTLE_MIN_S:-3} --max-s ${SETTLE_MAX_S:-12} $([ -f src/cfg.json ] && echo --rest-pairs $J/src/cfg.json) $([ -f src/pregoal/pregoal.json ] && echo --pre-goal $J/src/pregoal/pregoal.json) --gpu 0 > run/pack.log 2>&1; echo "settle rc=$?"
  python3 -c "import json;r=json.load(open('run/pack/settle_result.json'));print('gate',json.dumps(r.get('gate'))[:600]);print('pen_export',r.get('film_points_inside_items_at_export_start'),'pen',r.get('film_points_inside_items'))" > summary.txt 2>&1; ls run/pack >> summary.txt
  [ -f run/pack/start_poses.json ] && fin DONE "SETTLE_WROTE (run/pack/start_poses.json + start_film.json + *_points.npy)" || fin DONE "SETTLE_NO_OUTPUT (run/pack.log)"
fi
if [ "$MODE" = start ]; then
  timeout 3600 $PY isaac_pack.py --start --bundle $J/run/isaac --twin $J/src/twin --goal $G --out $J/run/pack --doab $HOME/rss/isaac_doab $([ -f src/cfg.json ] && echo --cfg $J/src/cfg.json) --gpu 0 > run/pack.log 2>&1; echo "start rc=$?"
  grep -h ISAAC_PACK run/pack.log | tail -1 > summary.txt; ls run/pack >> summary.txt
  [ -f run/pack/start_poses.json ] && fin DONE "START_OK (run/pack/start_poses.json + *_points.npy)" || fin DONE "START_GATE_FAILED (see run/pack/pack_result.json)"
fi
if [ "$MODE" = pack ]; then
  timeout 3600 $PY isaac_pack.py --bundle $J/run/isaac --twin $J/src/twin --goal $G --out $J/run/pack --doab $HOME/rss/isaac_doab $([ -f src/cfg.json ] && echo --cfg $J/src/cfg.json) --gpu 0 > run/pack.log 2>&1; echo "pack rc=$?"
  [ -f run/pack/goal.json ] && G=$J/run/pack/goal.json || fin DONE "PACK_NOGOAL (gate failed, see run/pack.log)"
fi
for k in $(seq 1 $NL); do timeout 2400 $PY $HOME/rss/isaac_doab/level1.py --bundle $J/run/isaac --twin $J/src/twin --goal $G --out $J/run/l1_$k > run/l1_$k.log 2>&1; echo "l1_$k rc=$?"; done
python3 - $J > summary.txt 2>&1 <<'EOF'
import json, sys, glob, os
J = sys.argv[1]
try:
    c = json.load(open(f"{J}/run/isaac/isaac_check.json")); print("check ok=%s tol=%s" % (c.get("ok"), c.get("tolerance", c.get("tol"))))
except Exception as e: print("check ERR", e)
for f in sorted(glob.glob(f"{J}/run/l1_*/level1_result.json")) + sorted(glob.glob(f"{J}/run/pack/level1/level1_result.json")):
    try:
        r = json.load(open(f)); ch = r.get("checks") or r.get("results") or []
        fails = ["%s:%s=%s" % (x["check"].get("measure"), json.dumps(x["check"].get("args"), separators=(",", ":"))[:90], str(x.get("value"))[:12]) for x in ch if not x.get("pass")]
        print(os.path.relpath(f, J), "pass=%s stable=%s worst=%s" % (r.get("pass"), r.get("stable"), str(r.get("worst_motion_after_settle"))[:60]), "%d/%d" % (len(ch) - len(fails), len(ch)), "fails:", fails[:40])
    except Exception as e: print(f, "ERR", e)
EOF
fin DONE "FG1DONE"
