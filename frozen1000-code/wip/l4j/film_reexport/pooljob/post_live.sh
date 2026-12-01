#!/bin/bash
# post_live.sh: post the deduped ec82a535 re-export (dedup_ec82/tiers.tsv: sid tier verdict sources) as 'live' pool jobs,
# tier 1 (L1 verdict not GOAL VALID) -> prio 4, tier 2 -> prio 5. Held (wait_live, wait.txt) and no-src scenes are skipped;
# film_queue.sh skips done/claimed/queued. 4 parallel posters per tier (order inside a tier does not matter).
cd ~/rss/film_reexport || exit 1; D=pooljob/post_live_$(date -u +%H%M); mkdir -p $D
for pr in ${POST_PRIOS:-1@4 2@5}; do set -- ${pr/@/ }
  awk -F'\t' -v t=$1 '$2==t{print $1}' dedup_ec82/tiers.tsv | grep -vxFf tools/wait_live.txt | grep -vxFf tools/wait.txt | grep -vxFf dedup_ec82/nosrc.txt > $D/t$1.txt
  split -n l/4 $D/t$1.txt $D/t$1_part_
  for f in $D/t$1_part_*; do bash pooljob/film_queue.sh -p $2 live - < $f > $f.out 2>&1 & done; wait
done
cat $D/*.out | awk '{print $1}' | sort | uniq -c
