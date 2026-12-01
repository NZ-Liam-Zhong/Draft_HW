#!/bin/bash
cd /tmp/v3r
M=/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/FIX1_DONE
until [ -f $M ]; do sleep 120; done
echo "marker seen $(date -u +%FT%TZ)" >> post.log
n=0
for b in batch_*; do id=r${b#batch_}
  grep -qx "$id" posted.txt 2>/dev/null && continue
  if [ $n -eq 1 ]; then until [ -f GO ]; do sleep 60; done; fi   # smoke: first job alone
  while [ $(gcloud storage ls 'gs://rss-frozen1000-sync/jobpool/queue/*v3r*' 'gs://rss-frozen1000-sync/jobpool/claimed/*v3r*' 2>/dev/null | grep -c '\.md$') -ge 40 ]; do sleep 90; done
  ./mkjob.sh $id $(tr '\n' ' ' < $b) && gcloud storage cp jobs/4_v3r_$id.md gs://rss-frozen1000-sync/jobpool/queue/ >/dev/null 2>&1 && echo $id >> posted.txt
  n=$((n+1))
done; echo ALLPOSTED >> posted.txt
