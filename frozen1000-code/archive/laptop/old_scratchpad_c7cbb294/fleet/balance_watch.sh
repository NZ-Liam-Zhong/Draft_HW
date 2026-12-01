#!/bin/bash
# Fleet balance watch (2026-11-14). Every 10 min, survey all VMs and print ONLY problem lines:
#   OVERLOAD: load per core > 1.4 for 2 checks in a row, or memory > 90%, or disk > 90%
#   IDLE: GPU < 10% and load < 4 for 3 checks in a row (capacity sitting unused)
# Uses plain ssh (laptop gcloud may expire). Output lines feed a Monitor.
S="ssh -o BatchMode=yes -o ConnectTimeout=15"
declare -A over idle
VMS="l4.asia-southeast1-a l4b.asia-southeast1-a l4d.asia-southeast1-c l4e.asia-southeast1-c l4f.asia-southeast1-c l4g.asia-southeast1-c l4h.asia-southeast1-c l4i.asia-southeast1-c l4j.asia-southeast1-c l4k.asia-southeast1-c l4m.asia-southeast1-c"
while true; do
  for v in $VMS; do
    n=${v%%.*}
    r=$(timeout 25 $S rss-fix-$v.domino-514406 'echo $(nproc) $(cut -d" " -f1 /proc/loadavg) $(free | awk "/Mem:/{printf \"%d\", 100*\$3/\$2}") $(df --output=pcent / | tail -1 | tr -dc 0-9) $(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits 2>/dev/null | head -1 | tr -dc 0-9)' 2>/dev/null)
    [ -z "$r" ] && { echo "UNREACHABLE $n"; continue; }
    set -- $r; cores=$1; load=$2; mem=$3; disk=$4; gpu=${5:-0}
    hi=$(awk -v l=$load -v c=$cores 'BEGIN{print (l/c>1.4)?1:0}')
    lo=$(awk -v l=$load -v g=$gpu 'BEGIN{print (g<10 && l<4)?1:0}')
    if [ "$hi" = 1 ]; then over[$n]=$(( ${over[$n]:-0}+1 )); else over[$n]=0; fi
    if [ "$lo" = 1 ]; then idle[$n]=$(( ${idle[$n]:-0}+1 )); else idle[$n]=0; fi
    [ "${over[$n]}" -ge 2 ] && echo "OVERLOAD $n load=$load/$cores cores gpu=$gpu% mem=$mem%"
    [ "$mem" -gt 90 ] && echo "MEMORY $n mem=$mem%"
    [ "$disk" -gt 90 ] && echo "DISK $n disk=$disk%"
    [ "${idle[$n]}" -eq 3 ] && echo "IDLE $n gpu=$gpu% load=$load (30 min)"
  done
  sleep 600
done
