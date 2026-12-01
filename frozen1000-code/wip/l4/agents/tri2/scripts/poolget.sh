#!/bin/bash
# poolget.sh: fetch finished tri2 pool jobs (work/pool_jobs.txt) into runs/<sid>/<out>/
G=gs://rss-frozen1000-sync/jobpool/out/tri2
while read J S O; do D=~/rss/agents/tri2/runs/$S/$O
  [ -f $D/level1/level1_result.json ] && continue
  if gsutil -q stat $G/$J/RESULT.md 2>/dev/null; then mkdir -p $D; gsutil -q cp $G/$J/out.tgz $D/ 2>/dev/null && tar xzf $D/out.tgz -C $D && rm $D/out.tgz; echo "$J $(gsutil cat $G/$J/RESULT.md | head -1)"; else echo "$J pending"; fi
done < ~/rss/agents/tri2/work/pool_jobs.txt
