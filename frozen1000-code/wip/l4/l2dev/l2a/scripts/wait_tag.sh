#!/bin/bash
# wait_tag.sh TAG MIN_DONE : poll every 4 min until >= MIN_DONE RESULT.md exist for jobs l2a_<TAG>_*
T=$1; N=$2
while true; do
  n=$(gsutil ls "gs://rss-frozen1000-sync/jobpool/out/l2a/l2a_${T}_*/RESULT.md" 2>/dev/null | wc -l)
  echo "$(date -u +%H:%M) $T done=$n"
  [ "$n" -ge "$N" ] && break
  sleep 240
done
