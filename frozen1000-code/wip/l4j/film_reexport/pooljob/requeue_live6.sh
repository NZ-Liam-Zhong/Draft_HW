#!/bin/bash
# requeue_live6.sh: coordinator 00:02Z bands (6 = bulk re-exports). Move my queued 4_/5_ film live jobs out of jobpool/queue/ and repost
# both tiers at band 6 with toolkit LATEST (tier 1 posted first). Claimed/running jobs untouched.
cd ~/rss/film_reexport; G=gs://rss-frozen1000-sync; D=pooljob/old_queue_band6_$(date -u +%H%M); mkdir -p $D
gsutil ls $G/jobpool/queue/ | grep -E '/[45]_film_live_' > $D/list.txt
cat $D/list.txt | xargs -P8 -I{} gsutil -q mv {} $D/ 2>/dev/null
echo "moved $(ls $D/*.md 2>/dev/null | wc -l)"
POST_PRIOS='1@6 2@6' bash pooljob/post_live.sh
