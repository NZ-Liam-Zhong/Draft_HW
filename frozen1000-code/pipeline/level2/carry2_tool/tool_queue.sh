#!/bin/bash
# queue TOOL-USE carry jobs (tool agent): tool_queue.sh [-p 4] [-t toolkit md5] [-T timeout min] <sid file>   (TAG env, default smoke)
# job file 4_tool_<jid>.md, jid = tool_<TAG>_<12 sid chars + 4 hex of md5(sid)>_<code md5 6>; out jobpool/out/tool/<jid>/ + scratch/l2op/combined_v3/<sid>/carry2_tool/
B=gs://rss-frozen1000-sync; C=$B/jobpool/inputs/l2op/carry2_tool; P=4; TAG=${TAG:-smoke}; REPS=1; GOVL=1fb4fd7244bd429c72f2b8abc865b8c3; TO=120
L2OVL=cca4582eb33aefcf20c283d2384f7d37
TKM=$(gsutil cat $B/jobpool/inputs/l2op/toolkit/LATEST 2>/dev/null | grep -o '[0-9a-f]\{32\}' | head -1)
while [ $# -gt 1 ]; do case $1 in -p) P=$2; shift 2;; -t) TKM=$2; shift 2;; -T) TO=$2; shift 2;; *) break;; esac; done
[[ $TKM =~ ^[0-9a-f]{32}$ ]] || { echo "need full toolkit md5 (-t)"; exit 2; }
RV=$( (gsutil cat $C/tool_job.sh $C/fgrip.py $C/carry_hook.py $C/tool_hook.py $C/jaw_widths.tsv $C/v3task.py 2>/dev/null; echo "$GOVL $REPS $TKM $L2OVL") | md5sum | cut -c1-6); TMP=$(mktemp -d)
for sid in $(grep -v '^#' "$1" | grep .); do
  s12=$(sed 's/^[a-z0-9_]*__//; s/raw_//; s/[^A-Za-z0-9]//g' <<< "$sid" | cut -c1-12)$(printf %s "$sid" | md5sum | cut -c1-4)
  jid="tool_${TAG}_${s12}_${RV}"; name="${P}_tool_${jid}.md"
  cat > $TMP/$name <<J
# Job $name  (owner tool)
Purpose: Level 2 CARRY TEST + TOOL-USE screw step (the scene's screwdriver / key / wrench / driver is carried to the screw head and drives the exported screw mechanism, contact gated) of $sid on the v3 CORE task. Code $RV.
Est: 1 Isaac process, ~10-60 min.
Needs: gpu
Runner: bash
Result: self
Timeout: $TO
Code: $C/ (tool_job.sh, fgrip.py, carry_hook.py, tool_hook.py, jaw_widths.tsv), toolkit l2tk_$TKM
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp $C/tool_job.sh ~/rss/pool/$jid/tool_job.sh
## Run
bash ~/rss/pool/$jid/tool_job.sh $jid $sid $TKM $GOVL $REPS $L2OVL $TO
## Output
gs://rss-frozen1000-sync/jobpool/out/tool/$jid/: RESULT.md (DONE/FAILED + verdict line), fgrip_summary.json, logs; copy in scratch/l2op/combined_v3/<sid>/carry2_tool/.
J
  if [ -n "${DRY:-}" ]; then echo "dry $name"; else gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name"; fi
done
rm -rf $TMP
