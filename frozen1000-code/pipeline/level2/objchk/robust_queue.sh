#!/bin/bash
# queue robustness jobs: robust_queue.sh [-p 4] [-t <toolkit md5>] [-r trials] [-L <dev level2.py md5>] <sid file>   (1 scene per job; jid = rob_<tag>_<sid12>_<code md5 6>)
B=gs://rss-frozen1000-sync; P=4; TAG=${TAG:-pilot}; TR=b0,n1,n2,n3,n4,n5,n6,n7,n8,s1,s2
TKM=$(gsutil cat $B/jobpool/inputs/l2op/toolkit/LATEST 2>/dev/null | grep -o '[0-9a-f]\{32\}' | head -1)
while [ $# -gt 1 ]; do case $1 in -p) P=$2; shift 2;; -t) TKM=$2; shift 2;; -r) TR=$2; shift 2;; -L) OVL=$2; shift 2;; *) break;; esac; done
[[ $TKM =~ ^[0-9a-f]{32}$ ]] || { echo "need full toolkit md5 (-t)"; exit 2; }
RV=$( (gsutil cat $B/jobpool/inputs/l2op/objchk/robust.py; gsutil cat $B/jobpool/inputs/l2op/objchk/robust_routine.py; [ -n "$OVL" ] && echo "$OVL") | md5sum | cut -c1-6); TMP=$(mktemp -d)
NT=$(tr ',' '\n' <<< "$TR" | grep -c .)
for sid in $(grep -v '^#' "$1" | grep .); do
  s12=$(sed 's/^[a-z0-9_]*__//; s/raw_//; s/[^A-Za-z0-9]//g' <<< "$sid" | cut -c1-12)
  jid="rob_${TAG}_${s12}_${RV}"; name="${P}_l2op_${jid}.md"; to=$((NT*12+30))
  cat > $TMP/$name <<J
# Job $name  (owner l2op @ l4b)
Purpose: object-level check (2) ROBUSTNESS of the released goal of $sid: control + perturbation trials $TR (one Isaac level2.py run each, L1 checks re-scored). Code $RV.
Est: 1 Isaac process at a time, ~$((NT*3))-$((NT*10)) min.
Runner: bash
Result: self
Timeout: $to
Code: gs://rss-frozen1000-sync/jobpool/inputs/l2op/objchk/ (+ mact4/mact_source.py), toolkit l2tk_$TKM
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/l2op/objchk/robust_job.sh ~/rss/pool/$jid/robust_job.sh
## Run
bash ~/rss/pool/$jid/robust_job.sh $jid $sid $TKM $TR $OVL
## Output
gs://rss-frozen1000-sync/jobpool/out/l2op/$jid/: RESULT.md (first line DONE/FAILED, then verdict line), robust_summary.json, per-trial robust.json + level2_result.json, logs.
J
  gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name"
done
rm -rf $TMP
