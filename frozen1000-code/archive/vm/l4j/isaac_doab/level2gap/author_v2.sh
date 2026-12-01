#!/bin/bash
# validation pass 2: re-author every validation scene with the current prompt into <sid>/graph_v2, upload to dev2
cd ~/rss/doab_level2gap
for s in $(cut -f1 <(gcloud storage cat gs://rss-frozen1000-sync/level2gap_dev2/queue.tsv) | sort -u); do
  mkdir -p $s/graph_v2 && cp $s/graph/facts.json $s/graph_v2/
  ~/rss/isaac/bin/python.real ~/rss/isaac_doab/level2gap/author.py $s/graph_v2/facts.json $s/graph_v2 2>&1 | tail -1 | cut -c1-260
  for f in facts.json workflow.json author.json; do gcloud storage cp -q $s/graph_v2/$f gs://rss-frozen1000-sync/level2gap_dev2/graphs/$s/$f; done
done
