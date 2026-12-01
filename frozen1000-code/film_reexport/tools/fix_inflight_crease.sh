#!/bin/bash
# Appends exported_on=73c4e201 to CREASE markers of the 4 crease jobs in flight at the 19:04Z pipe swap.
B=gs://rss-frozen1000-sync/film_reexport
L="openaoe__raw_019feb7b-3206-4b83-9ebc-d8a9a78ecc54_seg_1__t0000 caryx__EM1-1338 caryx__EM1-1343 caryx__EM1-1358"
for i in $(seq 1 120); do
  left=0
  for s in $L; do
    m=$(gsutil cat $B/out/$s/CREASE 2>/dev/null)
    if [ -z "$m" ]; then left=$((left+1)); continue; fi
    case "$m" in *exported_on=*) continue;; esac
    echo "$m exported_on=73c4e201" | gsutil -q cp - $B/out/$s/CREASE && echo "$(date -u +%TZ) fixed $s: $m"
  done
  [ $left -eq 0 ] && break; sleep 300
done
