#!/bin/bash
# Tags SELFCOLL markers of 4 jobs in flight at the 22:49Z swap b04f5cc6 -> 7d08262e (77febf09 f7e band); none is a rod scene.
B=gs://rss-frozen1000-sync/film_reexport
L="egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382:SELFCOLL egoinfinity__8be6936c868c4f9294a44baab587d3e3:SELFCOLL egoinfinity__916b2e03e1c14de6b47bf1ecfbae319b:SELFCOLL egoinfinity__91ab9c2539bd46ebaf0843b5df371dbd:SELFCOLL"
for i in $(seq 1 144); do
  left=0
  for e in $L; do s=${e%%:*}; k=${e##*:}
    m=$(gsutil cat $B/out/$s/$k 2>/dev/null)
    if [ -z "$m" ]; then left=$((left+1)); continue; fi
    case "$m" in *inflight_at_swap2249=*|held*|paired*) continue;; esac
    echo "$m inflight_at_swap2249=22:49Z(started_on=b04f5cc6=cb476c1d;no_f7e_band;not_a_rod_scene)" | gsutil -q cp - $B/out/$s/$k && echo "$(date -u +%TZ) fixed $s: $m"
  done
  [ $left -eq 0 ] && break; sleep 300
done
