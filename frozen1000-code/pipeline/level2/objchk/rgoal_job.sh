#!/bin/bash
# ROBUST-ONLY re-run of a combined v3 scene (l2op s1364; coordinator 23:36Z): robust part only, fgrip kept.
# usage: rgoal_job.sh <jobid> <sid> <toolkit_md5> [level2 overlay md5 (objchk/level2_<md5>.py)]
# Runs robust_job.sh -> out/l2op/<jobid>/robust/, then replaces scratch/l2op/combined_v3/<sid>/robust/ with it and
# rewrites the '## robust' section of combined_v3/<sid>/RESULT.md (fgrip section untouched); JOB_robust names this job.
set -u
JOB=$1; SID=$2; TKM=$3; L2OVL=${4:-}
B=gs://rss-frozen1000-sync; C=$B/jobpool/inputs/l2op/objchk; O=$B/jobpool/out/l2op/$JOB; CV=$B/scratch/l2op/combined_v3/$SID
D=$HOME/rss/pool/$JOB; mkdir -p $D; T0=$(date +%s)
gsutil -q cp $C/robust_job.sh $D/robust_job.sh || { sleep 20; gsutil -q cp $C/robust_job.sh $D/robust_job.sh; }
bash $D/robust_job.sh $JOB/robust $SID $TKM b0,s1,n1,n2,n3,s2,n4,n5,n6,n7,n8 "$L2OVL"; rrc=$?
gsutil -q cp $O/robust/RESULT.md $D/r.md 2>/dev/null
st=DONE; head -1 $D/r.md 2>/dev/null | grep -q DONE || st=FAILED
{ echo "# $JOB $st"; echo "host $(hostname)  $(date -u +%FT%TZ)  wall $(( $(date +%s) - T0 )) s  sid $SID  robust-only rc $rrc";
  echo; echo "## robust"; sed -n '2,$p' $D/r.md 2>/dev/null; } > $D/RESULT.md
for t in 1 2 3; do gsutil -q cp $D/RESULT.md $O/RESULT.md && break; sleep 10; done
if [ $st = DONE ]; then
  gsutil -q cp $CV/RESULT.md $D/cv_old.md 2>/dev/null || : > $D/cv_old.md
  { sed '/^## robust/,$d' $D/cv_old.md; echo "## robust   (robust-only re-run $JOB $(date -u +%FT%TZ))"; sed -n '2,$p' $D/r.md; } > $D/cv_new.md
  echo "$JOB $(date -u +%FT%TZ)" > $D/JOB_robust
  for t in 1 2 3; do gsutil -q -m rsync -d -r -x '.*\.usda$|.*\.usd$|.*\.mp4$|.*\.npz$' $O/robust $CV/robust && gsutil -q cp $D/cv_new.md $CV/RESULT.md && gsutil -q cp $D/JOB_robust $CV/JOB_robust && break; sleep 15; done
fi
