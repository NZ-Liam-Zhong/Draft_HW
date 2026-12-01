#!/bin/bash
# queue l2op bag spike jobs (band 3 per coordinator 2026-11-18T19:34Z): bag_queue.sh [-p 3] [-R 3] [-t tk] <sid>:<bag>:<item>:<mode> ...
B=gs://rss-frozen1000-sync; P=3; RP=3; TK=""; args=()
while [ $# -gt 0 ]; do case $1 in -p) P=$2; shift 2;; -R) RP=$2; shift 2;; -t) TK=$2; shift 2;; *) args+=("$1"); shift;; esac; done
[ -n "$TK" ] || TK=$(gsutil cat $B/jobpool/inputs/l2op/toolkit/LATEST | awk '{print $2}')
RV=$(gsutil cat $B/jobpool/inputs/l2op/bag/bag_routine.py | md5sum | cut -c1-6)
TMP=$(mktemp -d)
for a in "${args[@]}"; do
  IFS=: read sid bag item mode <<< "$a"
  jid="bag_${sid}_${mode}_${TK:0:6}_${RV}_R$RP"; name="${P}_l2op_${jid}.md"; to=$((RP*50+40))
  cat > $TMP/$name <<J
# Job $name  (owner l2op @ l4b)
Purpose: L2 bagging feasibility spike (object-level, no robot): bag_$mode on the RELEASED $sid (bag $bag, item $item), pinned toolkit l2tk_$TK, routine md5 $RV*, $RP repeats.
Est: 1 Isaac slot, ~$((15*RP))-$((40*RP)) min.
Runner: bash
Result: self
Timeout: $to
Toolkit: gs://rss-frozen1000-sync/jobpool/inputs/l2op/toolkit/l2tk_$TK.tgz; code gs://rss-frozen1000-sync/jobpool/inputs/l2op/bag/
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/l2op/bag/bag_job.sh ~/rss/pool/$jid/bag_job.sh
## Run
bash ~/rss/pool/$jid/bag_job.sh $jid $sid $TK $bag $item $mode $RP
## Output
gs://rss-frozen1000-sync/jobpool/out/l2op/$jid/: RESULT.md (first line DONE/FAILED), source.json, spec.json, r<k>/bag_test.json, r<k>/precheck.json, level2_r<k>.log, job.log.
J
  gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name"
done
rm -rf $TMP
