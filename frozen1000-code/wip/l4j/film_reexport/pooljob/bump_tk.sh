#!/bin/bash
# bump_tk.sh [--build]: after an exporter deploy/rebase. --build first runs build_tk.sh --upload (new LATEST toolkit).
# Then moves every still-queued film job whose toolkit tag != LATEST out of jobpool/queue/ (to pooljob/old_queue_<UTC>/) and
# reposts the same scene/mode/priority with LATEST via film_queue.sh (claimed/running jobs are left alone).
cd ~/rss/film_reexport || exit 1
[ "${1:-}" = --build ] && { bash pooljob/build_tk.sh --upload || exit 1; }
G=gs://rss-frozen1000-sync; TK=$(gsutil cat $G/jobpool/inputs/film/toolkit/LATEST | awk '{print $2}'); T6=${TK:0:6}
D=pooljob/old_queue_$(date -u +%H%M); mkdir -p $D; echo "LATEST $TK -> $D"
for Q in $(gsutil ls $G/jobpool/queue/ | grep '_film_.*\.md$' | grep -v "_${T6}\.md$"); do
  gsutil -q mv $Q $D/ 2>/dev/null || { echo "gone (claimed?) $Q"; continue; }
  f=$D/$(basename $Q); p=$(basename $Q | cut -d_ -f1)
  M=$(awk '/^Purpose:/{print $2}' $f); S=$(awk '/^Purpose:/{for(i=1;i<=NF;i++) if($i=="scene"){print $(i+1); exit}}' $f)
  echo "$p $M $S" >> $D/repost.txt; done
[ -s $D/repost.txt ] || { echo nothing to repost; exit 0; }
awk '{print $1, $2}' $D/repost.txt | sort -u | while read p M; do
  awk -v p=$p -v m=$M '$1==p && $2==m {print $3}' $D/repost.txt | bash pooljob/film_queue.sh -p $p $M - ; done | awk '{print $1}' | sort | uniq -c
