#!/bin/bash
# write fixes_staged/<sid>/ACCEPTED for every zero-margin scene whose VERIFY verdict is PASS* (batch rule: accepted)
cd ~/rss/fixes
for f in */ZM_EDITS.json; do s=$(dirname $f); [ -f $s/VERIFY.json ] || continue
  v=$(python3 -c "import json;print(json.load(open('$s/VERIFY.json')).get('verdict',''))")
  case "$v" in PASS*) gcloud storage ls gs://rss-frozen1000-sync/fixes_staged/$s/ACCEPTED >/dev/null 2>&1 && continue
    echo "ACCEPTED 2026-11-12 (zero-margin batch rule, coordinator-approved): region floor lowered 2 mm; $v; staged only, not yet released" > /tmp/zmacc
    gcloud storage cp -q /tmp/zmacc gs://rss-frozen1000-sync/fixes_staged/$s/ACCEPTED >/dev/null 2>&1 && echo "accepted $s";;
  esac
done
