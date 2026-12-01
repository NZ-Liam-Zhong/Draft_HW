#!/bin/bash
# IN-SIM PACKING pool job (pack tool, 2026-11-29): ONE released scene -> packed Level 1 goal + Level 1 evidence.
# usage: pack_job.sh <jobid> <sid> <toolkit_md5> [level2 overlay md5] [stages=pack,settle,l1,robust] [trials]
#   1) pack.py: plan -> in-sim packing (level2 overlay with --pre-attach + pack_pins/pack_routine) -> goal_pre ->
#      goal_settle -> L1 control.   2) only if CORE holds on the rested state and the L1 control passes:
#      robust.py (l2op objchk copy + --goal-dir = the packed goal): level1 control + nudge/shake trials (>= 80 % hold).
# out: gs://rss-frozen1000-sync/jobpool/out/pack/<jobid>/RESULT.md (line 1 DONE/FAILED) and
#      gs://rss-frozen1000-sync/scratch/pack/<sid>/ {verdict.txt, pack_summary.json, goal/, goal_pre/, pack/, robust/, logs}
# dev: PACK_ROOT (work root, default ~/rss/pool), PACK_CODE (local code dir instead of jobpool/inputs/pack), PACK_NOUP=1.
set -u
JOB=$1; SID=$2; TKM=$3; L2OVL=${4:-6776e3335e78074d5844147694c35e86}; STAGES=${5:-pack,settle,l1,robust}; TRIALS=${6:-b0,s1,n1,n2,n3,s2,n4,n5,n6,n7,n8}
B=gs://rss-frozen1000-sync; T=$B/jobpool/inputs/l2op/toolkit; C=$B/jobpool/inputs/pack; O=$B/jobpool/out/pack/$JOB; SO=$B/scratch/pack/$SID
IDX=$B/scratch/coordinator/release_scene_md5.tsv
RH=$HOME; W=${PACK_ROOT:-$RH/rss/pool}/$JOB/work; TKD=$W/tk
T0=$(date +%s); rm -rf "$W"; mkdir -p "$W"; LOG=$W/job.log; exec > >(tee -a "$LOG") 2>&1
up() { [ -n "${PACK_NOUP:-}" ] && return 0; for t in 1 2 3; do gsutil -q cp "$@" </dev/null && return 0; echo "upload try $t failed ($*)"; sleep $((10*t)); done; return 1; }
upr() { [ -n "${PACK_NOUP:-}" ] && return 0; for t in 1 2 3; do gsutil -q -m rsync -r -x '.*\.usda$|.*\.usd$|.*\.mp4$|.*\.npz$|.*doab_gripper_layer.*' "$1" "$2" </dev/null && return 0; sleep $((10*t)); done; return 1; }
fail() { echo "FAILED: $*"; printf "# %s FAILED\nhost %s  %s\nsid %s\nreason: %s\n" "$JOB" "$(hostname)" "$(date -u +%FT%TZ)" "$SID" "$*" > $W/RESULT.md
         up $W/RESULT.md $LOG $O/; exit 2; }
echo "start $(date -u +%FT%TZ) host $(hostname) load $(cut -d' ' -f1 /proc/loadavg) job $JOB sid $SID tk $TKM l2ovl $L2OVL stages $STAGES"
for p in rss/isaac/bin/python rss/isaac/bin/python.real rss/robosimstudio/.venv/bin/python; do [ -e $RH/$p ] || fail "runtime missing: ~/$p"; done
# 1. toolkit (pinned) + private HOME (as l2op robust_job.sh)
mkdir -p $TKD; ok=0
for i in 1 2 3; do gsutil -q cp $T/l2tk_$TKM.tgz $TKD/ && { ok=1; break; }; rm -f $TKD/l2tk_$TKM.tgz; sleep $((20*i)); done
[ $ok = 1 ] || fail "toolkit l2tk_$TKM.tgz fetch failed 3x"
[ "$(md5sum < $TKD/l2tk_$TKM.tgz | cut -c1-32)" = "$TKM" ] || fail "toolkit md5 mismatch"
tar xzf $TKD/l2tk_$TKM.tgz -C $TKD && rm $TKD/l2tk_$TKM.tgz
H=$W/home; mkdir -p $H/rss/isaac_doab
for e in $RH/.[!.]* ; do case $(basename $e) in .claude*|.codex*|.gemini|.ssh|.bash_history) ;; *) ln -s $e $H/ ;; esac; done
for e in $RH/rss/*; do b=$(basename $e); case $b in isaac_doab|pool|gap_src) ;; *) [ -e $TKD/rss/$b ] || ln -s $e $H/rss/$b ;; esac; done
for e in $RH/rss/isaac_doab/*; do b=$(basename $e); case $b in level2|level2gap) ;; *) [ -e $TKD/rss/isaac_doab/$b ] || ln -s $e $H/rss/isaac_doab/$b ;; esac; done
cp -al $TKD/rss/. $H/rss/
( cd $TKD && md5sum -c --quiet MANIFEST.txt ) || fail "toolkit files changed after extract"
# 2. code (own prefix jobpool/inputs/pack; l2op's live dirs are only read through these copies)
mkdir -p $W/code
FILES="pack.py pack_spec.py pack_pins.py pack_routine.py mouth.py mact_source.py v3task.py robust.py robust_routine.py level2_$L2OVL.py"
for f in $FILES; do
  if [ -n "${PACK_CODE:-}" ]; then cp $PACK_CODE/$f $W/code/ || fail "local code $f"; else
    ok=0; for i in 1 2 3; do gsutil -q cp $C/$f $W/code/ && { ok=1; break; }; sleep $((15*i)); done; [ $ok = 1 ] || fail "fetch $f"; fi; done
[ "$(md5sum < $W/code/level2_$L2OVL.py | cut -c1-32)" = "$L2OVL" ] || fail "level2 overlay md5 mismatch"
rm -f $H/rss/isaac_doab/level2/level2.py && cp $W/code/level2_$L2OVL.py $H/rss/isaac_doab/level2/level2.py
md5sum $W/code/*
# 3. pack + settle + L1 control
PST=$(echo "$STAGES" | tr ',' '\n' | grep -v robust | paste -sd, -)
HOME=$H nice -n 5 $RH/rss/robosimstudio/.venv/bin/python $W/code/pack.py $SID --work $W/run --release-index $IDX --stages "$PST" > $W/pack.log 2>&1
rc=$?
cp $W/pack.log $W/run/out/ 2>/dev/null
V=$(cut -f2 $W/run/out/verdict.txt 2>/dev/null)
echo "pack.py rc $rc verdict ${V:-none}: $(cut -f3 $W/run/out/verdict.txt 2>/dev/null | cut -c1-300)"
[ -n "$V" ] || { upr $W/run/out $SO; fail "no verdict (rc $rc): $(tail -3 $W/pack.log | tr '\n' ' ' | cut -c1-400)"; }
upr $W/run/out $SO
# 4. Level 1 evidence on the packed goal (robust part)
RV="not run"
if [ "$V" = PACKED_L1_CONTROL_PASS ] && echo "$STAGES" | grep -q robust; then
  HOME=$H nice -n 5 $RH/rss/robosimstudio/.venv/bin/python $W/code/robust.py $SID --work $W/rob --trials "$TRIALS" --release-index $IDX --goal-dir $W/run/out/goal --no-precision > $W/robust.log 2>&1
  rrc=$?
  RV=$(cat $W/rob/out/verdict.txt 2>/dev/null || echo "no robust verdict (rc $rrc): $(tail -2 $W/robust.log | tr '\n' ' ' | cut -c1-300)")
  mkdir -p $W/robout; cp $W/robust.log $W/robout/ 2>/dev/null
  ( cd $W/rob/out 2>/dev/null && for f in verdict.txt robust_summary.json source.json level1_control.log level2_*.log; do [ -s $f ] && cp $f $W/robout/; done
    for t in */; do t=${t%/}; mkdir -p $W/robout/$t; for f in robust.json level2_result.json level1_result.json grader_md5.json; do [ -s $t/$f ] && cp $t/$f $W/robout/$t/; done; done )
  upr $W/robout $SO/robust
fi
L1=$(echo "$RV" | grep -o 'L1 [A-Z]*' | head -1)
FINAL="EXCLUDED"; [ "$L1" = "L1 PASS" ] && FINAL="PASS"
{ echo "# $JOB DONE"; echo "host $(hostname)  $(date -u +%FT%TZ)  wall $(( $(date +%s) - T0 )) s  toolkit l2tk_$TKM +level2 ${L2OVL:0:8}  code pack.py $(md5sum < $W/code/pack.py | cut -c1-8) routine $(md5sum < $W/code/pack_routine.py | cut -c1-8) spec $(md5sum < $W/code/pack_spec.py | cut -c1-8)";
  echo "sid $SID"; echo "FINAL $FINAL"; echo "pack: $(cat $W/run/out/verdict.txt)"; echo "robust: $RV"; } > $W/RESULT.md
cp $W/RESULT.md $W/run/out/RESULT.md; up $W/RESULT.md $LOG $SO/
up $LOG $O/; up $W/RESULT.md $O/
cat $W/RESULT.md
