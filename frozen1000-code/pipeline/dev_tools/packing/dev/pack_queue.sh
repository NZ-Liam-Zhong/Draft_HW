#!/bin/bash
# queue IN-SIM PACKING jobs: pack_queue.sh [-p 3] [-t <toolkit md5>] [-L <level2 overlay md5>] [-T timeout min] [-s stages] <sid file>
# 1 scene per job; job file 3_pack_<jid>.md, jid = <12 chars of the sid><4 hex of md5(sid)>; code gs://rss-frozen1000-sync/jobpool/inputs/pack/
B=gs://rss-frozen1000-sync; C=$B/jobpool/inputs/pack; P=3; TO=240; L2OVL=6776e3335e78074d5844147694c35e86; STAGES=pack,settle,l1,robust
TKM=$(gsutil cat $B/jobpool/inputs/l2op/toolkit/LATEST 2>/dev/null | grep -o '[0-9a-f]\{32\}' | head -1)
while [ $# -gt 1 ]; do case $1 in -p) P=$2; shift 2;; -t) TKM=$2; shift 2;; -L) L2OVL=$2; shift 2;; -T) TO=$2; shift 2;; -s) STAGES=$2; shift 2;; *) break;; esac; done
[[ $TKM =~ ^[0-9a-f]{32}$ ]] || { echo "need full toolkit md5 (-t)"; exit 2; }
RV=$(gsutil cat $C/MD5SUMS 2>/dev/null | md5sum | cut -c1-6); TMP=$(mktemp -d)
for sid in $(grep -v '^#' "$1" | grep .); do
  s12=$(sed 's/^[a-z0-9_]*__//; s/raw_//; s/[^A-Za-z0-9]//g' <<< "$sid" | cut -c1-12)
  jid="${s12}$(printf %s "$sid" | md5sum | cut -c1-4)"; name="${P}_pack_${jid}.md"
  cat > $TMP/$name <<J
# Job $name  (owner pack)
Purpose: IN-SIM PACKING of $sid: simulate putting the task's items into its film bags, save the settled state as the Level 1 goal, then Level 1 evidence (control + nudge/shake trials). Code $RV.
Est: 1 Isaac process at a time, ~20-150 min.
Needs: gpu
Runner: bash
Result: self
Timeout: $TO
Code: $C/ (pack_job.sh, pack.py, pack_spec.py, pack_pins.py, pack_routine.py, robust.py = l2op objchk copy + --goal-dir, level2_$L2OVL.py), toolkit l2tk_$TKM
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp $C/pack_job.sh ~/rss/pool/$jid/pack_job.sh
## Run
bash ~/rss/pool/$jid/pack_job.sh $jid $sid $TKM $L2OVL $STAGES
## Output
gs://rss-frozen1000-sync/jobpool/out/pack/$jid/RESULT.md (first line DONE/FAILED, FINAL PASS/EXCLUDED, pack + robust verdict lines); scene files in gs://rss-frozen1000-sync/scratch/pack/$sid/.
J
  if [ -n "${DRY:-}" ]; then cat $TMP/$name; else gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name $sid"; fi
done
rm -rf $TMP
