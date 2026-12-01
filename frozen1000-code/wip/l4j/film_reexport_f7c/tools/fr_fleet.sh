#!/bin/bash
# fr_fleet.sh <queue file "sid priority"> <max parallel> <reserved slots>: slot-based backfill film worker.
# A scene is exported by exactly one VM: claimed with a create-only object gs://.../film_reexport/claims/<sid>
# (x-goog-if-generation-match:0). A new scene starts only while this VM has more than <reserved> free Isaac slots
# (other work keeps its slots; Level 2 gap jobs yield). Claims older than 4 h without a status are taken over.
# FR_YIELD = optional command; while it exits 0 no new scene starts (l4k: m34 orchestrator has priority).
# FR_RUNNER (default fr_scene.sh) / FR_DONE (default status.json) / FR_CLAIMS (default claims): run another per-scene job
#   with the same claim + yield machinery (l1_recheck.sh, done marker L1G, claims_l1g).
# Env: FR_SLOTS = Isaac slots on this VM (default 4); FR_GPU_GB = free GPU memory needed to start a scene (6).
Q=$1; N=${2:-1}; RES=${3:-0}; R=~/rss/film_reexport_f7c; B=gs://rss-frozen1000-sync/film_reexport; H=$(hostname)
SL=${FR_SLOTS:-4}
free_slots() { local n=0 i; for i in $(seq 0 $((SL-1))); do ( flock -n 9 ) 9>/tmp/isaac_slot_$i 2>/dev/null && n=$((n+1)); done; echo $n; }
gpu_free_gb() { nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits | awk -F', ' 'NR==1{print int(($2-$1)/1024)}'; }
RUNNER=${FR_RUNNER:-fr_scene.sh}; DONE=${FR_DONE:-status.json}; CL=${FR_CLAIMS:-claims}
claim() { echo "$H $(date -u +%FT%TZ)" | gsutil -q -h x-goog-if-generation-match:0 cp - $B/$CL/$1 2>/dev/null; }
claim_age_h() { local t; t=$(gsutil ls -l $B/$CL/$1 2>/dev/null | awk 'NR==1{print $2}'); [ -z "$t" ] && { echo -1; return; }
  echo $(( ( $(date -u +%s) - $(date -u -d "$t" +%s) ) / 3600 )); }
run_one() { local S=$1 P=$2
  bash $R/tools/$RUNNER $S $P | tail -1 >> $R/summary.jsonl 2>&1
  gsutil -q stat $B/stage_f7c/$S/$DONE 2>/dev/null || gsutil -q rm $B/$CL/$S 2>/dev/null   # not finished: release
}
for pass in $(seq 1 30); do
  left=0
  while read -r S P; do
    gsutil -q stat $B/stage_f7c/$S/$DONE 2>/dev/null && continue
    left=$((left+1))
    gsutil -q stat $B/src/$S/UPLOADED 2>/dev/null || continue
    grep -qxF $S $R/tools/wait.txt 2>/dev/null && continue
    # backfill only: a free Isaac slot beyond the reserved ones and >= FR_GPU_GB (default 6) GB GPU memory free
    while [ $(jobs -rp | wc -l) -ge $N ] || [ $(free_slots) -le $RES ] || [ $(gpu_free_gb) -lt ${FR_GPU_GB:-6} ] \
          || { [ -n "$FR_YIELD" ] && $FR_YIELD; }; do sleep 30; done
    if ! claim $S; then
      a=$(claim_age_h $S); [ "$a" -ge 4 ] 2>/dev/null || continue
      gsutil -q rm $B/$CL/$S 2>/dev/null; claim $S || continue
    fi
    run_one $S $P < /dev/null &
    sleep 5
  done < $Q
  wait
  echo "{\"fleet\": \"$H\", \"pass\": $pass, \"left\": $left}" >> $R/summary.jsonl
  [ $left -eq 0 ] && break; sleep 300
done
echo "{\"fleet_done\": \"$H\"}" >> $R/summary.jsonl
