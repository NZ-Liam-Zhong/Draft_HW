#!/bin/bash
# wait until all jobs listed in the given files have RESULT.md in out/l2b, or 3 h
end=$(( $(date +%s) + 10800 ))
while [ $(date +%s) -lt $end ]; do
  n=0; t=0; for j in $(cat "$@"); do t=$((t+1)); gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/l2b/$j/RESULT.md 2>/dev/null && n=$((n+1)); done
  echo "$(date -u +%T) $n/$t"; [ $n -ge $t ] && exit 0; sleep 240
done
