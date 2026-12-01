#!/bin/bash
# Level 2 COMBINED per-scene job (l2op s1346; coordinator 2026-11-28T19:39Z): v3 CORE task for everything.
#   1) floating-gripper doability per core outcome (fgrip_job.sh -> out/l2op/<jobid>/fgrip/)
#   2) robustness on the v3 task: control + 8 nudges + 2 shakes; soft-only scenes: soft nudges d1-d4 + 2 shakes (robust_job.sh -> <jobid>/robust/)
#   3) robot placement: NOT in this job; existing e47f35 placement results are reused (scenes without one get a separate place job)
# usage: combo_job.sh <jobid> <sid> <toolkit_md5> <gripper overlay md5> [reps=1] [timeout min] [level2 overlay md5 (fgrip only)]
# RESULT.md (out/l2op/<jobid>/): line 1 DONE/FAILED (DONE when both parts wrote a verdict), then both verdict lines.
set -u
JOB=$1; SID=$2; TKM=$3; GOVL=$4; REPS=${5:-1}; TOMIN=${6:-0}; L2OVL=${7-6776e3335e78074d5844147694c35e86}   # level2 overlay = live 5d4c0e66 + --pre-attach (bag pins) + start-state gripper iteration fix (s1446; fgrip and robust); "" = none
B=gs://rss-frozen1000-sync; C=$B/jobpool/inputs/l2op/objchk; O=$B/jobpool/out/l2op/$JOB
D=$HOME/rss/pool/$JOB; mkdir -p $D; T0=$(date +%s)
for f in fgrip_job.sh robust_job.sh; do gsutil -q cp $C/$f $D/$f || { sleep 20; gsutil -q cp $C/$f $D/$f; }; done
# fgrip gets 2/3 of the timeout; robust the rest (min 40 min)
FT=0; [ "$TOMIN" -gt 0 ] && FT=$(( TOMIN*2/3 ))
bash $D/fgrip_job.sh $JOB/fgrip $SID $TKM $GOVL $REPS "$L2OVL" $FT; frc=$?
bash $D/robust_job.sh $JOB/robust $SID $TKM b0,s1,n1,n2,n3,s2,n4,n5,n6,n7,n8 "$L2OVL"; rrc=$?
gsutil -q cp $O/fgrip/RESULT.md $D/f.md 2>/dev/null; gsutil -q cp $O/robust/RESULT.md $D/r.md 2>/dev/null
st=DONE; head -1 $D/f.md 2>/dev/null | grep -q DONE || st=FAILED; head -1 $D/r.md 2>/dev/null | grep -q DONE || st=FAILED
{ echo "# $JOB $st"; echo "host $(hostname)  $(date -u +%FT%TZ)  wall $(( $(date +%s) - T0 )) s  sid $SID  fgrip rc $frc  robust rc $rrc";
  echo; echo "## fgrip"; sed -n '2,$p' $D/f.md 2>/dev/null; echo; echo "## robust"; sed -n '2,$p' $D/r.md 2>/dev/null; } > $D/RESULT.md
for t in 1 2 3; do gsutil -q cp $D/RESULT.md $O/RESULT.md && break; sleep 10; done
# s1347 (coordinator 19:45Z): per-scene copy for the release step: scratch/l2op/combined_v3/<sid>/ (newest job wins; JOB names it)
CV=$B/scratch/l2op/combined_v3/$SID; echo "$JOB $(date -u +%FT%TZ)" > $D/JOB
for t in 1 2 3; do gsutil -q -m rsync -d -r -x '.*\.usda$|.*\.usd$|.*\.mp4$|.*\.npz$' $O $CV && gsutil -q cp $D/JOB $CV/JOB && break; sleep 15; done
