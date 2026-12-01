#!/bin/bash
# GX011139 crease export started 22:34Z on b04f5cc6 (full cb476c1d) -> its CREASE result also counts as SELFCOLL. Polls 60 s, max 6 h.
B=gs://rss-frozen1000-sync/film_reexport; S=egoinfinity__GX011139_a19bd67c8d4b; R=~/rss/film_reexport
for i in $(seq 360); do
  if gsutil -q stat $B/out/$S/SELFCOLL; then echo "$(date -u +%TZ) SELFCOLL already present: $(gsutil cat $B/out/$S/SELFCOLL)"; exit 0; fi
  C=$(gsutil cat $B/out/$S/CREASE 2>/dev/null)
  if [ -n "$C" ]; then
    if echo "$C" | grep -q '^ACCEPTED' && echo "$C" | grep -q 'pipe=b04f5cc6'; then
      SC=$(grep -c 'physxDeformableBody:selfCollision' $R/out/$S/isaac/scene.usda 2>/dev/null)
      L="ACCEPTED selfcoll=$SC (via crease_one, export started 22:34Z after rebase 22:30:54Z) ${C#ACCEPTED }"
      echo "$L" | gsutil -q cp - $B/out/$S/SELFCOLL; echo "$(date -u +%TZ) wrote: $L"
    else echo "$(date -u +%TZ) CREASE not ACC/b04f5cc6, left to selfcoll fleet: $C"; fi
    exit 0; fi
  sleep 60; done; echo timeout
