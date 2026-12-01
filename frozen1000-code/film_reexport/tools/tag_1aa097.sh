#!/bin/bash
# Ops audit 22:52Z: 1aa097 crease pool jobs whose L1 may have run on stale doab_eval 9aaf819a (22:35-22:47Z) -> tag CREASE DO_NOT_RELEASE.
# Exports used pinned pipe c90c8a24 = c3dacc18 (marker 'shared=' field is mislabelled live md5). All but 019ff06c are redone via selfcoll on 77febf09.
B=gs://rss-frozen1000-sync/film_reexport
L=$(cat ~/rss/film_reexport/diag_audit2252/tag_sids.txt)
for i in $(seq 1 48); do
  for s in $L; do
    m=$(gsutil cat $B/out/$s/CREASE 2>/dev/null); [ -z "$m" ] && continue
    case "$m" in *stale_l1_1aa097*) continue;; esac
    case "$m" in ACCEPTED*pipe=c90c8a24*rss-pool*) ;; *) continue;; esac
    t=$(echo "$m" | grep -o '2026-11-14T[0-9:]*Z' | head -1); [[ "$t" < "2026-11-14T22:30" ]] && continue
    echo "$m stale_l1_1aa097(exported_on=c3dacc18;L1_may_be_doab_eval_9aaf819a;DO_NOT_RELEASE;redo=selfcoll_77febf09)" | gsutil -q cp - $B/out/$s/CREASE && echo "$(date -u +%TZ) tagged $s"
  done
  [ -z "$(gsutil ls gs://rss-frozen1000-sync/jobpool/claimed/ 2>/dev/null | grep 1aa097)" ] && [ $i -gt 1 ] && break
  sleep 300
done
echo "$(date -u +%TZ) end"
