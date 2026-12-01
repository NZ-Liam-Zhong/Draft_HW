#!/bin/bash
# TOOL-USE variant (tool agent 2026-11-29): carry2j + tool_hook.py, fgrip.py --carry --tool. Out: jobpool/out/tool/<jobid>/ + scratch/l2op/combined_v3/<sid>/carry2_tool/
# dev: TOOL_CODE=<local dir> TOOL_OUT=<local dir> TOOL_W=<work dir> TOOL_NEG=1 (negative test) -> no bucket writes
# CARRY TEST (l2op s1378, coordinator 2026-11-29T03:05Z option D): fgrip.py --carry = fixed-joint attach, collision-free carry, place, release, hold, CORE checks. Out also copied to scratch/l2op/combined_v3/<sid>/carry/
# Level 2 FLOATING-GRIPPER doability pool job (l2op s645): ONE released scene, <reps> level2.py runs (planner_lib + primitives).
# usage: carry_job.sh <jobid> <sid> <toolkit_md5> <gripper overlay md5> [reps=1] [level2 overlay md5|""] [timeout min]
# v3 (s654): bag code (bag_spec, mouth, bag_pins) from inputs/l2op/bag; bag open step needs the level2 overlay with --pre-attach (level2_19428b66 = live 56585f70 + pre-attach hook)
# out: gs://rss-frozen1000-sync/jobpool/out/l2op/<jobid>/ {RESULT.md, verdict.txt, fgrip_summary.json, source.json,
#      rep<k>/{level2_result.json,level2_log.json}, level2_rep<k>.log, fgrip_routine.py, fgrip.log, job.log}
set -u
JOB=$1; SID=$2; TKM=$3; GOVL=$4; REPS=${5:-3}; L2OVL=${6:-}; TOMIN=${7:-0}; 
B=gs://rss-frozen1000-sync; T=$B/jobpool/inputs/l2op/toolkit; C=${TOOL_CODE:-$B/jobpool/inputs/l2op/carry2_tool}; BC=$B/jobpool/inputs/l2op/bag; O=${TOOL_OUT:-$B/jobpool/out/tool/$JOB}
IDX=$B/scratch/coordinator/release_scene_md5.tsv
RH=$HOME; W=${TOOL_W:-$RH/rss/pool/$JOB/work}; TKD=$W/tk
gcp() { case "$1$2" in *gs://*) gsutil -q cp "$@" ;; *) mkdir -p "$(dirname "$2")" 2>/dev/null; case "$2" in */) mkdir -p "$2" ;; esac; cp "$@" ;; esac; }
T0=$(date +%s); rm -rf "$W"; mkdir -p "$W"; LOG=$W/job.log; exec > >(tee -a "$LOG") 2>&1
up() { case "${@: -1}" in gs://*) ;; */) mkdir -p "${@: -1}"; cp "$@"; return 0 ;; *) mkdir -p "$(dirname "${@: -1}")"; cp "$@"; return 0 ;; esac; for t in 1 2 3; do gsutil -q cp "$@" </dev/null && return 0; echo "upload try $t failed ($*)"; sleep $((10*t)); done; return 1; }
fail() { echo "FAILED: $*"; printf "# %s FAILED\nhost %s  %s\nreason: %s\n" "$JOB" "$(hostname)" "$(date -u +%FT%TZ)" "$*" > $W/RESULT.md
         up $W/RESULT.md $LOG $O/; exit 2; }
echo "start $(date -u +%FT%TZ) host $(hostname) load $(cut -d' ' -f1 /proc/loadavg) job $JOB sid $SID tk $TKM gripper $GOVL reps $REPS"
for p in rss/isaac/bin/python rss/isaac/bin/python.real rss/robosimstudio/.venv/bin/python; do [ -e $RH/$p ] || fail "runtime missing: ~/$p"; done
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
ovl() {  # <name> <md5> <dest>: md5-pinned dev overlay (toolkit copy is a hardlink -> rm first)
  gcp $C/$1_$2.py $W/$1_ovl.py || fail "fetch $1 overlay $2"
  [ "$(md5sum < $W/$1_ovl.py | cut -c1-32)" = "$2" ] || fail "$1 overlay md5 mismatch"
  rm -f $3 && cp $W/$1_ovl.py $3; }
ovl gripper $GOVL $H/rss/isaac_doab/level2/gripper.py
[ -n "$L2OVL" ] && ovl level2 $L2OVL $H/rss/isaac_doab/level2/level2.py
if [ -n "${TOOL_PATCH:-}" ]; then   # dev: runtime patch stack under test (snapfix + engaged tool): plain copies over the overlay home
  for f in doab_eval.py level1.py snap_hold.py level2/level2.py level2/mech_runtime.py level2/tool_engage.py; do
    [ -e $TOOL_PATCH/isaac_doab/$f ] && { rm -f $H/rss/isaac_doab/$f; cp $TOOL_PATCH/isaac_doab/$f $H/rss/isaac_doab/$f; }; done
  echo "TOOL_PATCH $TOOL_PATCH:"; md5sum $H/rss/isaac_doab/snap_hold.py $H/rss/isaac_doab/level2/level2.py $H/rss/isaac_doab/level2/mech_runtime.py $H/rss/isaac_doab/level2/tool_engage.py
fi
mkdir -p $W/code
mkdir -p $W/code/bag
for f in $C/fgrip.py $C/fgrip_bag_hook.py $C/fgrip_joint_hook.py $C/carry_hook.py $C/tool_hook.py $C/mact_source.py $C/v3task.py $C/jaw_widths.tsv $BC/bag_spec.py $BC/mouth.py $BC/bag_pins.py; do
  case $f in $BC/*) d=$W/code/bag/ ;; *) d=$W/code/ ;; esac
  ok=0; for i in 1 2 3; do gcp $f $d && { ok=1; break; }; sleep $((15*i)); done; [ $ok = 1 ] || fail "fetch $f"; done
md5sum $W/code/* $W/code/bag/* 2>/dev/null
HOME=$H nice -n 5 $RH/rss/robosimstudio/.venv/bin/python $W/code/fgrip.py $SID --work $W/run --reps $REPS --carry --tool --release-index $IDX --bag-code $W/code/bag $( [ "$TOMIN" -gt 0 ] && echo --deadline-s $(( TOMIN*60 - 1200 - ($(date +%s) - T0) )) ) > $W/fgrip.log 2>&1
rc=$?
[ -s $W/run/out/source.json ] && up $W/run/out/source.json $O/
grep -q '^REFUSED' $W/fgrip.log && fail "$(grep -m1 '^REFUSED' $W/fgrip.log)"
[ -s $W/run/out/verdict.txt ] || fail "no verdict (rc $rc): $(tail -3 $W/fgrip.log | tr '\n' ' ')"
SRCL=$(python3 -c "import json;s=json.load(open('$W/run/out/source.json'));print(s['kind'],s['bundle_url'],'usda',s['scene_usda_md5'],'verified',s['verified'],'release_md5',s.get('release_md5'))")
{ echo "# $JOB DONE"; echo "host $(hostname)  $(date -u +%FT%TZ)  wall $(( $(date +%s) - T0 )) s  driver rc $rc  toolkit l2tk_$TKM +gripper ${GOVL:0:8}${L2OVL:+ +level2 ${L2OVL:0:8}} carry code $(md5sum < $W/code/fgrip.py | cut -c1-8)/$(md5sum < $W/code/carry_hook.py | cut -c1-8) tool $(md5sum < $W/code/tool_hook.py | cut -c1-8)${TOOL_NEG:+ NEGATIVE-TEST}";
  echo "source $SRCL"; echo; cat $W/run/out/verdict.txt; } > $W/RESULT.md
for d in $W/run/out/rep*/; do k=$(basename $d); for f in level2_result.json level2_log.json; do [ -s $d/$f ] && up $d/$f $O/$k/$f; done; done
[ -s $W/run/fgrip_routine.py ] && up $W/run/fgrip_routine.py $O/
for f in $W/run/bagspec_*.json; do [ -s "$f" ] && up "$f" $O/; done
up $W/run/out/fgrip_summary.json $W/run/out/verdict.txt $O/; up $W/run/out/level2_*.log $W/fgrip.log $LOG $O/; up $W/RESULT.md $O/
# per-scene copy for the release step / comparison with v9 (combined_v3/<sid>/fgrip)
case "$O" in gs://*) for t in 1 2 3; do gsutil -q -m rsync -r -x '.*\.usda$|.*\.usd$|.*\.mp4$|.*\.npz$' $O $B/scratch/l2op/combined_v3/$SID/carry2_tool && break; sleep 15; done ;; esac
