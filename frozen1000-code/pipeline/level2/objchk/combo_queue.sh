#!/bin/bash
# queue COMBINED Level 2 jobs (fgrip v3 + robustness v3): combo_queue.sh [-p 4] [-t <toolkit md5>] [-G <gripper md5>] [-n reps] [-T timeout min] <sid file>
# 1 scene per job; jid = cmb_<TAG>_<sid12>_<code md5 6>
B=gs://rss-frozen1000-sync; C=$B/jobpool/inputs/l2op/objchk; P=4; TAG=${TAG:-pilot}; REPS=1; GOVL=1fb4fd7244bd429c72f2b8abc865b8c3; TO=180
TKM=$(gsutil cat $B/jobpool/inputs/l2op/toolkit/LATEST 2>/dev/null | grep -o '[0-9a-f]\{32\}' | head -1)
while [ $# -gt 1 ]; do case $1 in -p) P=$2; shift 2;; -t) TKM=$2; shift 2;; -G) GOVL=$2; shift 2;; -n) REPS=$2; shift 2;; -T) TO=$2; shift 2;; *) break;; esac; done
[[ $TKM =~ ^[0-9a-f]{32}$ ]] || { echo "need full toolkit md5 (-t)"; exit 2; }
RV=$( (gsutil cat $C/combo_job.sh $C/fgrip.py $C/robust.py $C/robust_routine.py $C/v3task.py $C/fgrip_bag_hook.py $C/fgrip_joint_hook.py 2>/dev/null; echo "$GOVL $REPS $TKM") | md5sum | cut -c1-6); TMP=$(mktemp -d)
for sid in $(grep -v '^#' "$1" | grep .); do
  s12=$(sed 's/^[a-z0-9_]*__//; s/raw_//; s/[^A-Za-z0-9]//g' <<< "$sid" | cut -c1-12)
  jid="cmb_${TAG}_${s12}_${RV}"; name="${P}_l2op_${jid}.md"
  cat > $TMP/$name <<J
# Job $name  (owner l2op @ l4b)
Purpose: Level 2 combined test of $sid on the v3 CORE task: floating-gripper doability per core outcome ($REPS repeat) + robustness (control, 8 nudges or 4 soft nudges, 2 shakes). Code $RV.
Est: 1 Isaac process at a time, ~15-120 min.
Runner: bash
Result: self
Timeout: $TO
Code: $C/ (combo_job.sh, fgrip_job.sh, robust_job.sh, fgrip.py, robust.py, v3task.py, gripper_$GOVL.py), toolkit l2tk_$TKM
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp $C/combo_job.sh ~/rss/pool/$jid/combo_job.sh
## Run
bash ~/rss/pool/$jid/combo_job.sh $jid $sid $TKM $GOVL $REPS $TO
## Output
gs://rss-frozen1000-sync/jobpool/out/l2op/$jid/: RESULT.md (first line DONE/FAILED, then the fgrip and robust verdict lines), fgrip/ and robust/ subdirs with summaries + logs.
J
  gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name"
done
rm -rf $TMP
