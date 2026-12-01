#!/bin/bash
# retry starting stocked-out VMs every 3 min for up to 3 h; print a line when each comes up
left="rss-fix-l4c:asia-southeast1-b rss-fix-l4:asia-southeast1-a rss-fix-l4b:asia-southeast1-a"
for i in $(seq 1 60); do
  nl=""
  for v in $left; do IFS=: read n z <<< "$v"
    gcloud compute instances start $n --project domino-514406 --zone $z >/dev/null 2>&1
    if gcloud compute instances describe $n --project domino-514406 --zone $z --format='value(status)' 2>/dev/null | grep -q RUNNING; then echo "$(date +%H:%M:%S) $n RUNNING"; else nl="$nl $v"; fi
  done
  left=$nl; [ -z "$left" ] && { echo "all up"; exit 0; }
  sleep 180
done
echo "gave up after 3 h; still down:$left"
