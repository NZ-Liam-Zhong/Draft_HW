#!/bin/bash
# fgrip-only RE-RUN job (l2op s1438; coordinator DECISION A 2026-11-29T18:08Z): physical-grasp fgrip on the v3 CORE task with
# task-objects-only planning (fgrip 7237e0e2 + v3task 29b84501 END_ONLY: off-surface check scored at the end only, never planned).
# usage: fgre_job.sh <jobid> <sid> <toolkit_md5> <gripper overlay md5> [reps=1] [timeout min] [level2 overlay md5]
# out: jobpool/out/l2op/<jobid>/ (fgrip_job.sh layout) and scratch/l2op/combined_v3/<sid>/fgrip/ (replaced; the previous fgrip/
#      is kept once as combined_v3/<sid>/fgrip_v9pre/). combined_v3/<sid>/FGRIP_JOB names the job; RESULT.md fgrip section there is older.
set -u
JOB=$1; SID=$2; TKM=$3; GOVL=$4; REPS=${5:-1}; TOMIN=${6:-0}; L2OVL=${7-cca4582eb33aefcf20c283d2384f7d37}
B=gs://rss-frozen1000-sync; C=$B/jobpool/inputs/l2op/objchk; O=$B/jobpool/out/l2op/$JOB; CV=$B/scratch/l2op/combined_v3/$SID
D=$HOME/rss/pool/$JOB; mkdir -p $D
gsutil -q cp $C/fgrip_job.sh $D/fgrip_job.sh || { sleep 20; gsutil -q cp $C/fgrip_job.sh $D/fgrip_job.sh; }
FT=0; [ "$TOMIN" -gt 0 ] && FT=$(( TOMIN - 5 ))
bash $D/fgrip_job.sh $JOB $SID $TKM $GOVL $REPS "$L2OVL" $FT; rc=$?
gsutil -q cp $O/RESULT.md $D/f.md 2>/dev/null
head -1 $D/f.md 2>/dev/null | grep -q DONE || exit $rc
if ! gsutil -q ls $CV/fgrip_v9pre/ >/dev/null 2>&1 && gsutil -q ls $CV/fgrip/ >/dev/null 2>&1; then
  gsutil -q -m rsync -r $CV/fgrip $CV/fgrip_v9pre; fi
echo "$JOB $(date -u +%FT%TZ)" > $D/FGRIP_JOB
for t in 1 2 3; do gsutil -q -m rsync -d -r -x '.*\.usda$|.*\.usd$|.*\.mp4$|.*\.npz$|^work/.*' $O $CV/fgrip && gsutil -q cp $D/FGRIP_JOB $CV/FGRIP_JOB && break; sleep 15; done
exit 0
