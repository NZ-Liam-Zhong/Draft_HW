#!/bin/bash
# l2op bag spike pool job (coordinator 2026-11-18T19:34Z): object-level bag test of ONE released scene, ONE mode, R repeats.
# usage: bag_job.sh <jobid> <sid> <toolkit_md5> <bag> <item> <open|insert> [repeats=3] [per-run wall s=2400]
# out:   gs://rss-frozen1000-sync/jobpool/out/l2op/<jobid>/ {RESULT.md, source.json, spec.json, r<k>/bag_test.json,
#        r<k>/precheck.json, r<k>/final_state/*, level2_r<k>.log, job.log}
set -u
JOB=$1; SID=$2; TKM=$3; BAGN=$4; ITEM=$5; MODE=$6; REPS=${7:-3}; RW=${8:-2400}
B=gs://rss-frozen1000-sync; T=$B/jobpool/inputs/l2op/toolkit; C=$B/jobpool/inputs/l2op/bag; MC=$B/jobpool/inputs/l2op/mact; O=$B/jobpool/out/l2op/$JOB
RH=$HOME; W=$RH/rss/pool/$JOB/work; TKD=$W/tk; PYV=$RH/rss/robosimstudio/.venv/bin/python
T0=$(date +%s); rm -rf "$W"; mkdir -p "$W"; LOG=$W/job.log; exec > >(tee -a "$LOG") 2>&1
up() { for t in 1 2 3; do gsutil -q cp "$@" </dev/null && return 0; echo "upload try $t failed ($*)"; sleep $((10*t)); done; return 1; }
fail() { echo "FAILED: $*"; printf "# %s FAILED\nhost %s  %s\nreason: %s\n" "$JOB" "$(hostname)" "$(date -u +%FT%TZ)" "$*" > $W/RESULT.md
         gsutil -q cp $W/RESULT.md $LOG $O/; exit 2; }
echo "start $(date -u +%FT%TZ) host $(hostname) load $(cut -d' ' -f1 /proc/loadavg) job $JOB sid $SID tk $TKM bag $BAGN item $ITEM mode $MODE R $REPS"
for p in rss/isaac/bin/python rss/isaac/bin/python.real rss/robosimstudio/.venv/bin/python; do [ -e $RH/$p ] || fail "runtime missing: ~/$p"; done
# 1. toolkit
mkdir -p $TKD; ok=0
for i in 1 2 3; do gsutil -q cp $T/l2tk_$TKM.tgz $TKD/ && { ok=1; break; }; rm -f $TKD/l2tk_$TKM.tgz; sleep $((20*i)); done
[ $ok = 1 ] || fail "toolkit l2tk_$TKM.tgz fetch failed 3x"
[ "$(md5sum < $TKD/l2tk_$TKM.tgz | cut -c1-32)" = "$TKM" ] || fail "toolkit md5 mismatch"
tar xzf $TKD/l2tk_$TKM.tgz -C $TKD && rm $TKD/l2tk_$TKM.tgz
# 2. private HOME (as mact_job.sh)
H=$W/home; mkdir -p $H/rss/isaac_doab
for e in $RH/.[!.]* ; do case $(basename $e) in .claude*|.codex*|.gemini|.ssh|.bash_history) ;; *) ln -s $e $H/ ;; esac; done
for e in $RH/rss/*; do b=$(basename $e); case $b in isaac_doab|pool|gap_src) ;; *) [ -e $TKD/rss/$b ] || ln -s $e $H/rss/$b ;; esac; done
for e in $RH/rss/isaac_doab/*; do b=$(basename $e); case $b in level2|level2gap) ;; *) [ -e $TKD/rss/isaac_doab/$b ] || ln -s $e $H/rss/isaac_doab/$b ;; esac; done
cp -al $TKD/rss/. $H/rss/
( cd $TKD && md5sum -c --quiet MANIFEST.txt ) || fail "toolkit files changed after extract"
# 3. code
mkdir -p $W/code
for f in $C/level2_bag.py $C/bag_pins.py $C/bag_routine.py $C/bag_spec.py $C/mouth.py $C/bag_summary.py $MC/mact_source.py $C/l1_precheck.py; do
  ok=0; for i in 1 2 3; do gsutil -q cp $f $W/code/ && { ok=1; break; }; sleep $((15*i)); done; [ $ok = 1 ] || fail "fetch $f"; done
md5sum $W/code/*.py
L2D=$H/rss/isaac_doab/level2; cp $W/code/level2_bag.py $L2D/level2_bag.py
# 4. released source (mact_source rule) + goal film file
cd $W/code && $PYV -c "
import json,sys; sys.path.insert(0,'.'); import mact_source as M; from pathlib import Path
r=M.resolve('$SID', Path('$W/src'))
json.dump(r, open('$W/source.json','w'), default=str, indent=1); print(json.dumps(r, default=str)[:400])" > $W/source.log 2>&1 || fail "source: $(tail -2 $W/source.log)"
up $W/source.json $O/
SRCD=$(python3 -c "import json;r=json.load(open('$W/source.json'));s=r[0] if isinstance(r,list) else r;print(s and 'ok')")
[ "$SRCD" = ok ] || fail "REFUSED / no source: $(head -c 300 $W/source.json)"
S=$W/src/src; GJ=$W/src/level1_goal.json
GU=$(python3 -c "import json;r=json.load(open('$W/source.json'));s=r[0] if isinstance(r,list) else r;print(s.get('goal_url') or '')")
# v2.4: older kit releases (VERIFY.json without fr_l1_goal, e.g. de811901) carry no goal_url -> the scene's Level 1 goal
# (from_gcp/doability_level1/<sid>/doability/goal.json), recorded as goal_from in goal_from.txt
GFROM=source; if [ -z "$GU" ]; then GU=gs://rss-frozen1000-sync/from_gcp/doability_level1/$SID/doability/goal.json; GFROM=from_gcp_level1_fallback; fi
echo "$GFROM $GU" > $W/goal_from.txt; up $W/goal_from.txt $O/
# goal.json fetch can be lost under host load (s414: 019fe1eb FAILED w/o level1_goal.json) -> retry explicitly
for t in 1 2 3; do [ -s $GJ ] && break; [ -n "$GU" ] && gsutil -q cp "$GU" $GJ || sleep 10; done
[ -s $GJ ] || fail "goal fetch: no level1_goal.json from '$GU'"
for f in $(python3 -c "import json;g=json.load(open('$GJ'));print(' '.join(v['file'] for v in (g.get('deformable_points') or {}).values() if 'file' in v))" 2>/dev/null); do
  mkdir -p $(dirname $W/src/$f); [ -n "$GU" ] && gsutil -q cp $(dirname $GU)/$f $W/src/$f || echo "goal film $f not fetched"; done   # v2.4: keep subdir (fb51a9f7 tools/bag_1_goal.npy)
# 5. spec
$PYV -P $W/code/bag_spec.py --usda $S/isaac/scene.usda --task $S/twin/task.json --bag $BAGN --item $ITEM --goal $GJ --out $W/spec.json > $W/spec.log 2>&1 || fail "spec: $(tail -3 $W/spec.log)"
cat $W/spec.log; up $W/spec.json $O/
if [ "$MODE" = insert ] && [ "$(python3 -c "import json;print(json.load(open('$W/spec.json')).get('item_rigid', True))")" = False ]; then
  fail "ITEM_NOT_RIGID: $ITEM is deformable / no RigidBodyAPI -> bag_insert v2 drives rigid items only (not a scene result)"; fi
# v2.4: item under another rigid item with no uncovered sibling for this bag -> the test must start with the top item
CPK=$(python3 -c "import json;s=json.load(open('$W/spec.json'));print(s.get('item_pick',''))")
if [ "$MODE" = insert ] && [ "${CPK#requested item covered}" != "$CPK" ]; then
  fail "ITEM_COVERED: $CPK -> insert the covering item first (not a scene result)"; fi
# 6. runs
for k in $(seq 1 $REPS); do
  o=$W/r$k; mkdir -p $o
  echo "run $k start $(date -u +%T)"
  HOME=$H OMNI_KIT_ACCEPT_EULA=YES BAG_SPEC=$W/spec.json BAG_MODE=$MODE timeout $((RW+300)) nice -n 5 $RH/rss/isaac/bin/python $L2D/level2_bag.py --bundle $S/isaac --twin $S/twin \
     --routine $W/code/bag_routine.py --pre-attach $W/code/bag_pins.py --out $o --grippers 1 --settle 0.5 \
     --max-seconds 200 --max-wall $RW --no-finger-monitor --palm-check-every 0 > $W/level2_r$k.log 2>&1
  echo "run $k rc $? end $(date -u +%T): $(grep -m1 'BAG RESULT\|BAG ERROR' $W/level2_r$k.log | cut -c1-300)"
  if [ -s $o/final_state/goal_final.json ]; then
    HOME=$H timeout 1500 $PYV -P $W/code/l1_precheck.py --bundle $S/isaac --twin $S/twin --goal $o/final_state/goal_final.json --json $o/precheck.json > $o/precheck.log 2>&1
    echo "precheck $k rc $?: $(grep -c FILM_IN_RIGID $o/precheck.log) FILM_IN_RIGID lines"
  fi
  up -r $o $O/; up $W/level2_r$k.log $O/
done
# 7. summary
$PYV $W/code/bag_summary.py $W > $W/summary.txt 2>&1
{ echo "# $JOB DONE"; echo "host $(hostname)  $(date -u +%FT%TZ)  wall $(( $(date +%s) - T0 )) s  toolkit l2tk_$TKM  mode $MODE  repeats $REPS";
  echo "source $(python3 -c "import json;r=json.load(open('$W/source.json'));s=r[0];print(s['kind'],'usda',s['scene_usda_md5'],'verified',s['verified'],'release',s.get('release_md5'))")";
  echo; cat $W/summary.txt; } > $W/RESULT.md
up $LOG $O/; up $W/RESULT.md $O/
