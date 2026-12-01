#!/bin/bash
# collect.sh -> table of l2a pool job results: jobid | result line(s)
B=gs://rss-frozen1000-sync/jobpool/out/l2a
for d in $(gsutil ls $B/ 2>/dev/null); do d=${d%/}; j=$(basename $d)
  r=$(gsutil cat $d/RESULT.md 2>/dev/null) || { echo "$j PENDING"; continue; }
  echo "$j $(echo "$r" | head -1 | awk '{print $3}') | $(echo "$r" | sed -n '/^results:/,$p' | sed 1d | tr '\n' ' ' | cut -c1-230)"
done
