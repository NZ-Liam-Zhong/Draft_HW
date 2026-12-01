#!/bin/bash
# queue robot-placement jobs: place_queue.sh [-p 4] [-n 5] <sid file>   (n scenes per job; jid = plc_<tag>_<k>_<code md5 6>)
B=gs://rss-frozen1000-sync; P=4; N=5; TAG=${TAG:-pilot}
while [ $# -gt 1 ]; do case $1 in -p) P=$2; shift 2;; -n) N=$2; shift 2;; *) break;; esac; done
RV=$(gsutil cat $B/jobpool/inputs/l2op/objchk/place.py | md5sum | cut -c1-6); TMP=$(mktemp -d); k=0
mapfile -t S < <(grep -v '^#' "$1" | grep .)
for ((i=0; i<${#S[@]}; i+=N)); do
  k=$((k+1)); ids=$(IFS=,; echo "${S[*]:i:N}"); n=$(tr ',' '\n' <<< "$ids" | grep -c .)
  jid="plc_${TAG}_${k}_${RV}"; name="${P}_l2op_${jid}.md"; to=$((n*60+30))
  cat > $TMP/$name <<J
# Job $name  (owner l2op @ l4b)
Purpose: ROBOT PLACEMENT (planar base-pose search + reach v3, static, no Isaac) on $n released scenes: $ids. Code place.py $RV*.
Est: CPU only, ~$((n*8))-$((n*40)) min, 1 core.
Runner: bash
Result: self
Timeout: $to
Code: gs://rss-frozen1000-sync/jobpool/inputs/l2op/objchk/ (+ mact4/mact_source.py)
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/l2op/objchk/place_job.sh ~/rss/pool/$jid/place_job.sh
## Run
bash ~/rss/pool/$jid/place_job.sh $jid $ids
## Output
gs://rss-frozen1000-sync/jobpool/out/l2op/$jid/: RESULT.md (first line DONE/FAILED, then per-scene verdict), place_<sid>.json/.log, reach_<sid>_{base,c*}.json, source_<sid>.json, job.log.
J
  gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name"
done
rm -rf $TMP
