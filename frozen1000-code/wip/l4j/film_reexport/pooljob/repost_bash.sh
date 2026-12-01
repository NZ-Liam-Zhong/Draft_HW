#!/bin/bash
# repost_bash.sh: move still-queued old (non-bash) film jobs out of queue/ and repost them bash-runnable with toolkit LATEST.
G=gs://rss-frozen1000-sync; D=~/rss/film_reexport/pooljob/old_queue; mkdir -p $D; : > $D/crease.sids; : > $D/volbind.sids
for Q in $(gsutil ls $G/jobpool/queue/ | grep '_film_.*\.md$'); do
  gsutil cat $Q | grep -q '^Runner: bash' && continue
  gsutil -q mv $Q $D/ 2>/dev/null || { echo "gone (claimed?) $Q"; continue; }
  f=$D/$(basename $Q); M=$(awk '/^Purpose:/{print $2}' $f); S=$(awk '/^Purpose:/{for(i=1;i<=NF;i++) if($i=="scene"){print $(i+1); exit}}' $f)
  echo $S >> $D/$M.sids; done
wc -l $D/crease.sids $D/volbind.sids
bash ~/rss/film_reexport/pooljob/film_queue.sh -p 5 crease - < $D/crease.sids | awk '{print $1}' | sort | uniq -c
bash ~/rss/film_reexport/pooljob/film_queue.sh -p 4 volbind - < $D/volbind.sids | awk '{print $1}' | sort | uniq -c
