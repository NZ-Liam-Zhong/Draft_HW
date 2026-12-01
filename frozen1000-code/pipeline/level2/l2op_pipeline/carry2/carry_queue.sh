#!/bin/bash
# queue carry-test jobs: carry_queue.sh [-p 4] [-t toolkit md5] [-T timeout min] [-N nobj.tsv] <sid file>   (TAG env, default smoke)
# -N <sid TAB planned task objects>: per-sid Timeout = max(-T, scene wall budget max(30, 3 x N) min + 25) (inbox 11-29 19:25Z: >33 objects -> budget + 20 min, +5 setup)
B=gs://rss-frozen1000-sync; C=$B/jobpool/inputs/l2op/carry2; P=4; TAG=${TAG:-smoke}; REPS=1; GOVL=1fb4fd7244bd429c72f2b8abc865b8c3; TO=120
L2OVL=cca4582eb33aefcf20c283d2384f7d37
TKM=$(gsutil cat $B/jobpool/inputs/l2op/toolkit/LATEST 2>/dev/null | grep -o '[0-9a-f]\{32\}' | head -1)
while [ $# -gt 1 ]; do case $1 in -p) P=$2; shift 2;; -t) TKM=$2; shift 2;; -T) TO=$2; shift 2;; -N) NOBJ=$2; shift 2;; *) break;; esac; done
[[ $TKM =~ ^[0-9a-f]{32}$ ]] || { echo "need full toolkit md5 (-t)"; exit 2; }
RV=$( (gsutil cat $C/carry_job.sh $C/fgrip.py $C/carry_hook.py $C/jaw_widths.tsv $C/v3task.py 2>/dev/null; echo "$GOVL $REPS $TKM $L2OVL") | md5sum | cut -c1-6); TMP=$(mktemp -d)
for sid in $(grep -v '^#' "$1" | grep .); do
  s12=$(sed 's/^[a-z0-9_]*__//; s/raw_//; s/[^A-Za-z0-9]//g' <<< "$sid" | cut -c1-12)$(md5sum <<< "$sid" | cut -c1-4)  # +4-hex sid hash: openaoe segs of one recording shared the 12-char prefix (s1423)
  TOS=$TO; if [ -n "$NOBJ" ]; then n=$(awk -F'\t' -v s="$sid" '$1==s{print $2}' "$NOBJ" | head -1); [ -n "$n" ] && { b=$(( n*3 > 30 ? n*3 : 30 )); [ $((b+25)) -gt $TO ] && TOS=$((b+25)); }; fi
  jid="cry2_${TAG}_${s12}_${RV}"; name="${P}_l2op_${jid}.md"
  cat > $TMP/$name <<J
# Job $name  (owner l2op @ l4b)
Purpose: Level 2 CARRY TEST (path feasibility: fixed-joint attach, collision-free carry, place, release, hold, CORE checks) of $sid on the v3 CORE task; v9 NOT_DOABLE scene. Code $RV.
Est: 1 Isaac process, ~5-40 min.
Runner: bash
Result: self
Timeout: $TOS
Code: $C/ (carry_job.sh, fgrip.py, carry_hook.py, jaw_widths.tsv), toolkit l2tk_$TKM
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp $C/carry_job.sh ~/rss/pool/$jid/carry_job.sh
## Run
bash ~/rss/pool/$jid/carry_job.sh $jid $sid $TKM $GOVL $REPS $L2OVL $TOS
## Output
gs://rss-frozen1000-sync/jobpool/out/l2op/$jid/: RESULT.md (DONE/FAILED + carry verdict line), fgrip_summary.json, logs; copy in scratch/l2op/combined_v3/<sid>/carry2/.
J
  gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name"
done
rm -rf $TMP
