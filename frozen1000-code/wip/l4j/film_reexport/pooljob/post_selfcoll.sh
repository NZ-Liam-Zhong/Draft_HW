#!/bin/bash
# post_selfcoll.sh: post the selfcoll re-exports (tools/q_selfcoll.txt) as pool jobs in priority order: p1 -> prio 4, p2 -> 5, p3/9 -> 6.
# Held scenes (tools/wait_selfcoll.txt, tools/wait.txt) are skipped; film_queue.sh skips done/claimed/queued/no-src.
cd ~/rss/film_reexport || exit 1
for pr in "0 4" "1 4" "2 5" "3 6" "9 6"; do set -- $pr
  awk -v q=$1 '$2==q{print $1}' tools/q_selfcoll.txt | grep -vxFf tools/wait_selfcoll.txt | grep -vxFf tools/wait.txt | bash pooljob/film_queue.sh -p $2 selfcoll -
done
