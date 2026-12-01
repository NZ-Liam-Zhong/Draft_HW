#!/bin/bash
# queue floating-gripper doability jobs: fgrip_queue.sh [-p 4] [-t <toolkit md5>] [-G <gripper overlay md5>] [-n reps] [-L <level2 md5>] <sid file>
# 1 scene per job; jid = fgr_<tag>_<sid12>_<code md5 6>
B=gs://rss-frozen1000-sync; P=4; TAG=${TAG:-smoke}; REPS=3; GOVL=1fb4fd7244bd429c72f2b8abc865b8c3; OVL=
TKM=$(gsutil cat $B/jobpool/inputs/l2op/toolkit/LATEST 2>/dev/null | grep -o '[0-9a-f]\{32\}' | head -1)
while [ $# -gt 1 ]; do case $1 in -p) P=$2; shift 2;; -t) TKM=$2; shift 2;; -G) GOVL=$2; shift 2;; -n) REPS=$2; shift 2;; -L) OVL=$2; shift 2;; *) break;; esac; done
[[ $TKM =~ ^[0-9a-f]{32}$ ]] || { echo "need full toolkit md5 (-t)"; exit 2; }
RV=$( (gsutil cat $B/jobpool/inputs/l2op/objchk/fgrip.py $B/jobpool/inputs/l2op/objchk/fgrip_bag_hook.py $B/jobpool/inputs/l2op/objchk/fgrip_joint_hook.py 2>/dev/null; echo "$GOVL $OVL $REPS") | md5sum | cut -c1-6); TMP=$(mktemp -d)
for sid in $(grep -v '^#' "$1" | grep .); do
  s12=$(sed 's/^[a-z0-9_]*__//; s/raw_//; s/[^A-Za-z0-9]//g' <<< "$sid" | cut -c1-12)
  jid="fgr_${TAG}_${s12}_${RV}"; name="${P}_l2op_${jid}.md"; to=$((REPS*100+30))
  cat > $TMP/$name <<J
# Job $name  (owner l2op @ l4b)
Purpose: Level 2 floating-gripper doability of $sid: grasp->carry->place per task object + rigid mechanism ops from the released start, scene L1 checks scored ($REPS repeats). Code $RV.
Est: 1 Isaac process at a time, ~$((REPS*10))-$((REPS*45)) min.
Runner: bash
Result: self
Timeout: $to
Code: gs://rss-frozen1000-sync/jobpool/inputs/l2op/objchk/ (fgrip.py, gripper_$GOVL.py), toolkit l2tk_$TKM
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/l2op/objchk/fgrip_job.sh ~/rss/pool/$jid/fgrip_job.sh
## Run
bash ~/rss/pool/$jid/fgrip_job.sh $jid $sid $TKM $GOVL $REPS "$OVL" $to
## Output
gs://rss-frozen1000-sync/jobpool/out/l2op/$jid/: RESULT.md (first line DONE/FAILED, then verdict line), fgrip_summary.json, per-rep level2_result.json + level2_log.json, logs.
J
  gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name"
done
rm -rf $TMP
