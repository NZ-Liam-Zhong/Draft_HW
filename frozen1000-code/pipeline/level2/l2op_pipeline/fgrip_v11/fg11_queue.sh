#!/bin/bash
# queue fgrip v11 jobs: fg11_queue.sh [-p 4] [-t toolkit md5] [-T timeout min] <sid file>   (TAG env, default smoke)
B=gs://rss-frozen1000-sync; C=$B/jobpool/inputs/l2op/objchk11; P=4; TAG=${TAG:-smoke}; REPS=1; GOVL=1fb4fd7244bd429c72f2b8abc865b8c3; TO=120
L2OVL=cca4582eb33aefcf20c283d2384f7d37; PLOVL=e1af724b4db023fde8f28a84a93570fa
TKM=$(gsutil cat $B/jobpool/inputs/l2op/toolkit/LATEST 2>/dev/null | grep -o '[0-9a-f]\{32\}' | head -1)
while [ $# -gt 1 ]; do case $1 in -p) P=$2; shift 2;; -t) TKM=$2; shift 2;; -T) TO=$2; shift 2;; *) break;; esac; done
[[ $TKM =~ ^[0-9a-f]{32}$ ]] || { echo "need full toolkit md5 (-t)"; exit 2; }
RV=$( (gsutil cat $C/fgrip11_job.sh $C/fgrip.py $C/jaw_widths.tsv $C/v3task.py 2>/dev/null; echo "$GOVL $REPS $TKM $PLOVL $L2OVL") | md5sum | cut -c1-6); TMP=$(mktemp -d)
for sid in $(grep -v '^#' "$1" | grep .); do
  s12=$(sed 's/^[a-z0-9_]*__//; s/raw_//; s/[^A-Za-z0-9]//g' <<< "$sid" | cut -c1-12)
  jid="fg11_${TAG}_${s12}_${RV}"; name="${P}_l2op_${jid}.md"
  cat > $TMP/$name <<J
# Job $name  (owner l2op @ l4b)
Purpose: Level 2 floating-gripper doability v11 (close-sweep check = centre pinch, wide-close retry, tip-on-support fallback, jaw sized from object extents) of $sid on the v3 CORE task; re-run of a v9 NOT_DOABLE scene. Code $RV.
Est: 1 Isaac process, ~5-60 min.
Runner: bash
Result: self
Timeout: $TO
Code: $C/ (fgrip11_job.sh, fgrip.py, planner_$PLOVL.py, jaw_widths.tsv), toolkit l2tk_$TKM
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp $C/fgrip11_job.sh ~/rss/pool/$jid/fgrip11_job.sh
## Run
bash ~/rss/pool/$jid/fgrip11_job.sh $jid $sid $TKM $GOVL $REPS $L2OVL $TO $PLOVL
## Output
gs://rss-frozen1000-sync/jobpool/out/l2op/$jid/: RESULT.md (DONE/FAILED + fgrip verdict line), fgrip_summary.json, logs; copy in scratch/l2op/combined_v3/<sid>/fgrip_v11/.
J
  gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name"
done
rm -rf $TMP
