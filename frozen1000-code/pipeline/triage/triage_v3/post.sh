#!/bin/bash
cd /tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/triage
for b in batch_*; do id=b${b#batch_}
  grep -q "^$id$" started.txt posted2.txt 2>/dev/null && continue
  while [ $(gcloud storage ls 'gs://rss-frozen1000-sync/jobpool/queue/*v3t*' 'gs://rss-frozen1000-sync/jobpool/claimed/*v3t*' 2>/dev/null | grep -c '\.md$') -ge 40 ]; do sleep 90; done
  ./mkjob.sh $id $(cat $b) && gcloud storage cp jobs/4_v3t_$id.md gs://rss-frozen1000-sync/jobpool/queue/ >/dev/null 2>&1 && echo $id >> posted2.txt
done; echo ALLPOSTED >> posted2.txt
