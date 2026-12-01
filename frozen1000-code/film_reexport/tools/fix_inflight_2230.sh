#!/bin/bash
# Tags markers of the 5 jobs in flight at the 22:30:54Z swap c90c8a24 -> b04f5cc6 (cb476c1d selfcoll): their export started on c90c8a24.
B=gs://rss-frozen1000-sync/film_reexport
L="caryx__EM1-1368:CREASE egoinfinity__b19caf26696a42ef8435bbb46c4356cd:CREASE egoinfinity__e943303ae0214653bb389bdea862f4e5:CREASE egoinfinity__GX011100_b0db79d7b6b2:CREASE egoinfinity__GX011068_773772c0fb18:VOLBIND"
for i in $(seq 1 144); do
  left=0
  for e in $L; do s=${e%%:*}; k=${e##*:}
    m=$(gsutil cat $B/out/$s/$k 2>/dev/null)
    if [ -z "$m" ]; then left=$((left+1)); continue; fi
    case "$m" in *inflight_at_swap=*|held*|paired*) continue;; esac
    echo "$m inflight_at_swap=22:30:54Z(started_on=c90c8a24;selfcoll_not_guaranteed)" | gsutil -q cp - $B/out/$s/$k && echo "$(date -u +%TZ) fixed $s: $m"
  done
  [ $left -eq 0 ] && break; sleep 300
done
