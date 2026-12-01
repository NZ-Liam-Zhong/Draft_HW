#!/bin/bash
# queue ROBUST-ONLY re-runs (rgoal_job.sh) of combined v3 scenes: rgoal_queue.sh [-p 4] [-t <toolkit md5>] [-T timeout min] [-L level2 overlay md5] <sid file>
# jid = rob_<TAG>_<sid12>_<code md5 6>
B=gs://rss-frozen1000-sync; C=$B/jobpool/inputs/l2op/objchk; P=4; TAG=${TAG:-rgoal}; TO=90; L2OVL=
TKM=$(gsutil cat $B/jobpool/inputs/l2op/toolkit/LATEST 2>/dev/null | grep -o '[0-9a-f]\{32\}' | head -1)
while [ $# -gt 1 ]; do case $1 in -p) P=$2; shift 2;; -t) TKM=$2; shift 2;; -T) TO=$2; shift 2;; -L) L2OVL=$2; shift 2;; *) break;; esac; done
if [ -n "$L2OVL" ] && [ ${#L2OVL} -ne 32 ]; then   # expand a short overlay md5 to the full one (robust_job.sh fetches level2_<md5 32>.py)
  f=$(gsutil ls "$C/level2_${L2OVL}*.py" 2>/dev/null | grep -E 'level2_[0-9a-f]{32}\.py$'); [ $(echo "$f" | grep -c .) -eq 1 ] || { echo "overlay $L2OVL not unique/found in $C" >&2; exit 1; }
  L2OVL=$(basename "$f" .py); L2OVL=${L2OVL#level2_}; fi
[[ $TKM =~ ^[0-9a-f]{32}$ ]] || { echo "need full toolkit md5 (-t)"; exit 2; }
RV=$( (gsutil cat $C/rgoal_job.sh $C/robust_job.sh $C/robust.py $C/robust_routine.py $C/v3task.py 2>/dev/null; echo "$TKM $L2OVL") | md5sum | cut -c1-6); TMP=$(mktemp -d)
for sid in $(grep -v '^#' "$1" | grep .); do
  s12=$(sed 's/^[a-z0-9_]*__//; s/raw_//; s/[^A-Za-z0-9]//g' <<< "$sid" | cut -c1-12)$(md5sum <<< "$sid" | cut -c1-4)  # +4-hex sid hash: openaoe segs of one recording shared the 12-char prefix (s1423)
  jid="rob_${TAG}_${s12}_${RV}"; name="${P}_l2op_${jid}.md"
  cat > $TMP/$name <<J
# Job $name  (owner l2op @ l4b)
Purpose: Level 2 combined v3, ROBUST part only (re-score) for $sid: control + 8 nudges + 2 shakes on the v3 CORE task; replaces combined_v3/<sid>/robust. Code $RV.
Est: 1 Isaac process at a time, ~5-40 min.
Runner: bash
Result: self
Timeout: $TO
Code: $C/ (rgoal_job.sh, robust_job.sh, robust.py, robust_routine.py, v3task.py), toolkit l2tk_$TKM
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp $C/rgoal_job.sh ~/rss/pool/$jid/rgoal_job.sh
## Run
bash ~/rss/pool/$jid/rgoal_job.sh $jid $sid $TKM $L2OVL
## Output
gs://rss-frozen1000-sync/jobpool/out/l2op/$jid/: RESULT.md (first line DONE/FAILED + robust verdict), robust/ subdir.
J
  gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name"
done
rm -rf $TMP
