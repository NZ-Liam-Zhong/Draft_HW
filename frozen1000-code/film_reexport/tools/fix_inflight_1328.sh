#!/bin/bash
# Tags LIVE markers of l4j jobs in flight at the 13:28:56Z swap faeb6dd5 -> 05fb206e (tf2 stick-film iterations): exported on faeb6dd5.
B=gs://rss-frozen1000-sync/film_reexport
L="egoinfinity__8b05e381eb0b419486478931465e9359 openaoe__raw_019ff200-9d7a-46e8-a561-9bfdc9c5be62_seg_5__t0125 caryx__EM1-1310"
for i in $(seq 1 144); do left=0
  for s in $L; do m=$(gsutil cat $B/out/$s/LIVE 2>/dev/null)
    case "$m" in *inflight_at_swap=*) continue;; esac
    if [ -z "$m" ] || ! echo "$m" | grep -q 'pipe=05fb206e' || ! echo "$m" | grep -q ' rss-fix-l4j$'; then left=$((left+1)); continue; fi
    t=$(echo "$m" | grep -o '20[0-9-]*T[0-9:]*Z' | tail -1)
    echo "$m inflight_at_swap=13:28:56Z(exported_on=faeb6dd5;pre_tf2)" | gsutil -q cp - $B/out/$s/LIVE && echo "$(date -u +%TZ) tagged $s ($t)"
  done; [ $left -eq 0 ] && break; sleep 300; done
echo "$(date -u +%TZ) done left=$left"
