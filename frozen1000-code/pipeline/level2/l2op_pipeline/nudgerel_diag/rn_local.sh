#!/bin/bash
# DEV (s1457) nudge-release diagnostic: rj_local.sh with dev routine 71ac3436 (trace + ramp/horizontal variants), out scratch/l2op/test/nudgerel/
# object-level check (2) ROBUSTNESS pool job (l2op s537): ONE released scene, 11 level2.py runs (control + 8 nudges + 2 shakes).
# usage: robust_job.sh <jobid> <sid> <toolkit_md5> [trials=b0,n1..n8,s1,s2]
# out: gs://rss-frozen1000-sync/jobpool/out/l2op/<jobid>/ {RESULT.md, verdict.txt, robust_summary.json, source.json,
#      <trial>/{robust.json,level2_result.json}, level2_<trial>.log, robust.log, job.log}
set -u
JOB=$1; SID=$2; TKM=$3; TRIALS=${4:-b0,s1,n1,n2,n3,s2,n4,n5,n6,n7,n8}; L2OVL=${5:-}   # optional: md5 of a dev level2.py (objchk/level2_<md5>.py) replacing the toolkit one
B=gs://rss-frozen1000-sync; T=$B/jobpool/inputs/l2op/toolkit; C=/home/test/rss/doab_level2gap/dev/l2op_nudgerel; M=$B/jobpool/inputs/l2op/mact4; O=$B/scratch/l2op/test/nudgerel/$JOB
IDX=$B/scratch/coordinator/release_scene_md5.tsv
RH=$HOME; W=$RH/rss/pool/$JOB/work; TKD=$W/tk
T0=$(date +%s); rm -rf "$W"; mkdir -p "$W"; LOG=$W/job.log; exec > >(tee -a "$LOG") 2>&1
up() { for t in 1 2 3; do gsutil -q cp "$@" </dev/null && return 0; echo "upload try $t failed ($*)"; sleep $((10*t)); done; return 1; }
fail() { echo "FAILED: $*"; printf "# %s FAILED\nhost %s  %s\nreason: %s\n" "$JOB" "$(hostname)" "$(date -u +%FT%TZ)" "$*" > $W/RESULT.md
         gsutil -q cp $W/RESULT.md $LOG $O/; exit 2; }
echo "start $(date -u +%FT%TZ) host $(hostname) load $(cut -d' ' -f1 /proc/loadavg) job $JOB sid $SID tk $TKM trials $TRIALS"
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
if [ -n "$L2OVL" ]; then   # dev level2.py overlay (pinned by md5; the toolkit copy is a hardlink -> rm first)
  gsutil -q cp $C/level2_$L2OVL.py $W/level2_ovl.py || fail "fetch level2 overlay $L2OVL"
  [ "$(md5sum < $W/level2_ovl.py | cut -c1-32)" = "$L2OVL" ] || fail "level2 overlay md5 mismatch"
  rm -f $H/rss/isaac_doab/level2/level2.py && cp $W/level2_ovl.py $H/rss/isaac_doab/level2/level2.py
fi
mkdir -p $W/code
for f in $C/robust.py $C/robust_routine.py $C/mact_source.py $C/v3task.py; do   # s555: objchk mact_source (eval flat layout)
  ok=0; for i in 1 2 3; do gsutil -q cp $f $W/code/ && { ok=1; break; }; sleep $((15*i)); done; [ $ok = 1 ] || fail "fetch $f"; done
md5sum $W/code/*.py
HOME=$H nice -n 5 $RH/rss/robosimstudio/.venv/bin/python $W/code/robust.py $SID --work $W/run --trials "$TRIALS" --no-early-stop --no-precision --release-index $IDX > $W/robust.log 2>&1
rc=$?
[ -s $W/run/out/source.json ] && up $W/run/out/source.json $O/
grep -q '^REFUSED' $W/robust.log && fail "$(grep -m1 '^REFUSED' $W/robust.log)"
[ -s $W/run/out/verdict.txt ] || fail "no verdict (rc $rc): $(tail -3 $W/robust.log | tr '\n' ' ')"
SRCL=$(python3 -c "import json;s=json.load(open('$W/run/out/source.json'));print(s['kind'],s['bundle_url'],'usda',s['scene_usda_md5'],'verified',s['verified'],'release_md5',s.get('release_md5'))")
{ echo "# $JOB DONE"; echo "host $(hostname)  $(date -u +%FT%TZ)  wall $(( $(date +%s) - T0 )) s  driver rc $rc  toolkit l2tk_$TKM${L2OVL:+ +level2 ${L2OVL:0:8}}  code $(md5sum < $W/code/robust.py | cut -c1-8)/$(md5sum < $W/code/robust_routine.py | cut -c1-8)";
  echo "source $SRCL"; echo; cat $W/run/out/verdict.txt; } > $W/RESULT.md
for t in $(cd $W/run/out && ls -d */ 2>/dev/null | tr -d /); do for f in robust.json level2_result.json; do [ -s $W/run/out/$t/$f ] && up $W/run/out/$t/$f $O/$t/$f; done; done
[ -s $W/run/out/l1_control/level1_result.json ] && up $W/run/out/l1_control/level1_result.json $W/run/out/l1_control/grader_md5.json $O/l1_control/
[ -s $W/run/out/level1_control.log ] && up $W/run/out/level1_control.log $O/
up $W/run/out/robust_summary.json $W/run/out/verdict.txt $O/; up $W/run/out/level2_*.log $W/robust.log $LOG $O/; up $W/RESULT.md $O/
