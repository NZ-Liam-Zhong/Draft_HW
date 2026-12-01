#!/bin/bash
# Tags LIVE markers of l4j jobs in flight at the 05:20:58Z swap 68b518aa -> faeb6dd5 (pkg6 film material): their export ran on 68b518aa (old soft film).
B=gs://rss-frozen1000-sync/film_reexport
L="egoinfinity__GX011507_26a25e1d2475 egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084"
for i in $(seq 1 120); do left=0
  for s in $L; do m=$(gsutil cat $B/out/$s/LIVE 2>/dev/null)
    case "$m" in *inflight_at_swap=*) continue;; esac
    if [ -z "$m" ] || ! echo "$m" | grep -q faeb6dd5; then left=$((left+1)); continue; fi
    echo "$m inflight_at_swap=05:20:58Z(exported_on=68b518aa;old_soft_film;superseded_by_pkg6_reexport)" | gsutil -q cp - $B/out/$s/LIVE && echo "$(date -u +%TZ) tagged $s"
  done; [ $left -eq 0 ] && break; sleep 300; done
