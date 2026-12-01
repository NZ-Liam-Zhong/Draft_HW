#!/bin/bash
S="ssh -o ConnectTimeout=20 rss-fix-l4f.asia-southeast1-c.domino-514406"
for i in $(seq 1 100); do
  out=$(timeout 100 $S 'B=gs://rss-frozen1000-sync/jobpool; echo Q $(gcloud storage ls $B/queue/ 2>/dev/null | grep -c v3f); echo C $(gcloud storage ls $B/claimed/ 2>/dev/null | grep v3f | grep -vc lock); echo D $(gcloud storage ls $B/done/ 2>/dev/null | grep -c v3f); gcloud storage ls $B/out/v3f/ 2>/dev/null | wc -l' 2>/dev/null | tr '\n' ' ')
  echo "$(date +%H:%M) $out" >> poll.log
  d=$(echo "$out" | sed 's/.*D \([0-9]*\).*/\1/'); [ "$d" -ge 8 ] 2>/dev/null && break
  sleep 240
done
