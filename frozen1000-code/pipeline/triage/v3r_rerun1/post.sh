#!/bin/bash
cd /tmp/v3r_stage; mkdir -p jobs; touch posted.txt
for b in batches/batch_*; do id=r${b##*_}
  grep -qx "$id" posted.txt && continue
  while [ $(gcloud storage ls 'gs://rss-frozen1000-sync/jobpool/queue/*v3r*' 'gs://rss-frozen1000-sync/jobpool/claimed/*v3r*' 2>/dev/null | grep -c '\.md$') -ge 40 ]; do sleep 90; done
  ./mkjob.sh $id $(cat $b) && gcloud storage cp jobs/4_v3r_$id.md gs://rss-frozen1000-sync/jobpool/queue/ >/dev/null 2>&1 && echo $id >> posted.txt
done; echo ALLPOSTED >> posted.txt
