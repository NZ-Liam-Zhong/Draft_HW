#!/bin/bash
# fr_worker.sh <queue file: "sid priority" lines> <parallel> : run fr_one.sh over a queue; a scene whose source is
# not uploaded yet (no src/<sid>/UPLOADED) is left for the next pass; passes repeat until every scene has a
# status.json in the bucket (or 12 passes). One summary line per scene in ~/rss/film_reexport/summary.jsonl
Q=$1; N=${2:-3}; R=~/rss/film_reexport; B=gs://rss-frozen1000-sync/film_reexport
one() { S=$1; P=$2; B=gs://rss-frozen1000-sync/film_reexport
  gsutil -q stat $B/out/$S/status.json 2>/dev/null && return
  gsutil -q stat $B/src/$S/UPLOADED 2>/dev/null || { echo "{\"scene\": \"$S\", \"waiting_for_upload\": true}"; return; }
  # a scene with a RELEASED fix waits for its re-upload from the fixed NAS folder (src/<sid>/BASE)
  if grep -qxF $S ~/rss/film_reexport/tools/released.txt 2>/dev/null; then
    gsutil -q stat $B/src/$S/BASE 2>/dev/null || { echo "{\"scene\": \"$S\", \"waiting_for_fixed_source\": true}"; return; }; fi
  bash ~/rss/film_reexport/tools/fr_scene.sh $S $P | tail -1; }
export -f one
for pass in $(seq 1 12); do
  cat $Q | xargs -P $N -L 1 bash -c 'one $0 $1' >> $R/summary.jsonl 2>&1
  left=0; while read -r S P; do gsutil -q stat $B/out/$S/status.json 2>/dev/null || left=$((left+1)); done < $Q
  echo "{\"worker\": \"$Q\", \"pass\": $pass, \"left\": $left}" >> $R/summary.jsonl
  [ $left -eq 0 ] && break; sleep 600
done
echo "{\"worker_done\": \"$Q\"}" >> $R/summary.jsonl
