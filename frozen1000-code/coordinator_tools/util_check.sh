#!/bin/bash
# util_check.sh: flag under-used rented GPU VMs while pool work is queued (user 2026-11-16: "make sure cloud machines aren't badly under-used").
# Prints UTIL lines only for problems:
#   - a running VM whose GPU memory is under 25% and whose load is under 25% of its cores while the queue has > 20 jobs;
#   - a running Spot runner with no pool_runner loop.
# Never changes anything.
P="--project domino-514406"; B=gs://rss-frozen1000-sync/jobpool
q=$(timeout 60 gcloud storage ls $B/queue/ 2>/dev/null | wc -l)
timeout 60 gcloud compute instances list $P --filter='status=RUNNING' --format='value(name,zone.basename(),labels.pool)' 2>/dev/null |
while read -r n z pool; do
  r=$(timeout 25 ssh -n -o BatchMode=yes -o ConnectTimeout=8 $n.$z.domino-514406 \
    'g=$(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits 2>/dev/null | head -1 | awk -F", " "{printf \"%d\", 100*\$1/\$2}"); l=$(cut -d" " -f2 /proc/loadavg); c=$(nproc); pr=$(pgrep -fc "pool_runner.sh loop"); echo "${g:-0} $l $c $pr"' 2>/dev/null)
  [ -z "$r" ] && continue
  read g l c pr <<< "$r"
  [ "$pool" = spot ] && [ "${pr:-0}" -eq 0 ] && echo "UTIL $n: Spot runner with no pool_runner loop (queue $q)"
  [ "$pool" = cpu ] && continue
  [ $q -gt 20 ] && [ "${g:-0}" -lt 25 ] && awk -v l=$l -v c=$c 'BEGIN{exit !(l < 0.25*c)}' && echo "UTIL $n: under-used (GPU mem ${g}%, load $l/$c) with $q jobs queued"
done
