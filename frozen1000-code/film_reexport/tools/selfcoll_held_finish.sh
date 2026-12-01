#!/bin/bash
# waits for diag_selfcoll paired_check, regenerates tools/wait_selfcoll.txt, uploads held list, rebuilds toolkit
cd ~/rss/film_reexport
while pgrep -f 'paired_check.py part_0' > /dev/null; do sleep 30; done
cp tools/wait_selfcoll.txt tools/wait_selfcoll.txt.bak_$(date -u +%H%M)
{ cat diag_selfcoll/part_0*.tsv | awk '$2=="paired"{print $1}'; cat tools/wait_crease.txt tools/wait_volbind.txt 2>/dev/null
  echo egoinfinity__d69e00640c1d4d86b4efa53fa4e626a3; echo egoinfinity__8c34603b0a7b428e915b277e776fe2e4; } | grep . | sort -u > tools/wait_selfcoll.txt
cat diag_selfcoll/part_0*.tsv > diag_selfcoll/paired.tsv
{ echo "# selfcoll (cb476c1d) held scenes $(date -u +%FT%TZ): reason"; awk '{print $1}' tools/q_selfcoll.txt | while read s; do
  if grep -qxF $s tools/wait_selfcoll.txt; then echo "$s held: paired goal / special (wait_selfcoll)"; elif grep -qxF $s tools/wait.txt; then echo "$s held: waiting_for_fix (wait.txt)"; fi; done; } > diag_selfcoll/held.txt
gsutil -q cp diag_selfcoll/held.txt gs://rss-frozen1000-sync/film_reexport/diag/selfcoll_held.txt
gsutil -q cp diag_selfcoll/paired.tsv gs://rss-frozen1000-sync/film_reexport/diag/selfcoll_paired.tsv
bash pooljob/build_tk.sh --upload
echo "done $(date -u +%TZ) wait_selfcoll=$(wc -l < tools/wait_selfcoll.txt) held=$(grep -vc '^#' diag_selfcoll/held.txt)"
