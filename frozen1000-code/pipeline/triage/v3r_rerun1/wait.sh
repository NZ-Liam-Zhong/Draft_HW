#!/bin/bash
H=rss-fix-l4f.asia-southeast1-c.domino-514406
for i in $(seq 1 400); do
  n=$(timeout 60 ssh $H 'gcloud storage ls "gs://rss-frozen1000-sync/jobpool/out/v3r/*/RESULT.md" 2>/dev/null | wc -l')
  p=$(timeout 60 ssh $H 'tail -1 /tmp/v3r_stage/posted.txt')
  echo "$(date +%T) results=$n last_posted=$p"
  [ "$n" -ge 57 ] && exit 0
  sleep 300
done
