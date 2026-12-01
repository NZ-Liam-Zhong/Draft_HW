#!/bin/bash
# queue fgrip-only RE-RUN jobs (fgre_job.sh): fgre_queue.sh [-p 5] [-t tk] [-G gripper] [-n reps] [-T min] <sid file>; jid fgre_<TAG>_<sid12+4>_<RV>
B=gs://rss-frozen1000-sync; C=$B/jobpool/inputs/l2op/objchk; P=5; TAG=${TAG:-rr}; REPS=1; GOVL=1fb4fd7244bd429c72f2b8abc865b8c3; TO=130
TKM=$(gsutil cat $B/jobpool/inputs/l2op/toolkit/LATEST 2>/dev/null | grep -o '[0-9a-f]\{32\}' | head -1)
while [ $# -gt 1 ]; do case $1 in -p) P=$2; shift 2;; -t) TKM=$2; shift 2;; -G) GOVL=$2; shift 2;; -n) REPS=$2; shift 2;; -T) TO=$2; shift 2;; *) break;; esac; done
[[ $TKM =~ ^[0-9a-f]{32}$ ]] || { echo "need full toolkit md5 (-t)"; exit 2; }
RV=$( (gsutil cat $C/fgre_job.sh $C/fgrip.py $C/fgrip_job.sh $C/v3task.py $C/fgrip_bag_hook.py $C/fgrip_joint_hook.py 2>/dev/null; echo "$GOVL $REPS $TKM") | md5sum | cut -c1-6); TMP=$(mktemp -d)
for sid in $(grep -v '^#' "$1" | grep .); do
  s12=$(sed 's/^[a-z0-9_]*__//; s/raw_//; s/[^A-Za-z0-9]//g' <<< "$sid" | cut -c1-12)$(md5sum <<< "$sid" | cut -c1-4)  # +4-hex sid hash: openaoe segs of one recording shared the 12-char prefix (s1423)
  jid="fgre_${TAG}_${s12}_${RV}"; name="${P}_l2op_${jid}.md"
  cat > $TMP/$name <<J
# Job $name  (owner l2op @ l4b)
Purpose: Level 2 fgrip-only re-run of $sid (v3 CORE task, task objects only, off-surface scored at end; $REPS repeat). Code $RV.
Est: 1 Isaac process, ~5-120 min.
Runner: bash
Result: self
Timeout: $TO
Code: $C/ (fgre_job.sh, fgrip_job.sh, fgrip.py, v3task.py, gripper_$GOVL.py), toolkit l2tk_$TKM
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp $C/fgre_job.sh ~/rss/pool/$jid/fgre_job.sh
## Run
bash ~/rss/pool/$jid/fgre_job.sh $jid $sid $TKM $GOVL $REPS $TO
## Output
gs://rss-frozen1000-sync/jobpool/out/l2op/$jid/: RESULT.md (DONE/FAILED + fgrip verdict), fgrip_summary.json, logs; copied to scratch/l2op/combined_v3/<sid>/fgrip/.
J
  gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name"
done
rm -rf $TMP
