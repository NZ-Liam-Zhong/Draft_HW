#!/bin/bash
: > /tmp/v3s_all.jsonl
for j in $(ssh rss-fix-l4f.asia-southeast1-c.domino-514406 'gcloud storage ls "gs://rss-frozen1000-sync/jobpool/out/v3s/*/RESULT.md"' | sed 's#.*/v3s/\(s[0-9]*\)/.*#\1#'); do
  ssh rss-fix-l4f.asia-southeast1-c.domino-514406 "gcloud storage cat gs://rss-frozen1000-sync/jobpool/out/v3s/$j/summary.jsonl" >> /tmp/v3s_all.jsonl; echo "$j $(head -1 <(ssh rss-fix-l4f.asia-southeast1-c.domino-514406 "gcloud storage cat gs://rss-frozen1000-sync/jobpool/out/v3s/$j/RESULT.md" ))"
done
wc -l /tmp/v3s_all.jsonl
