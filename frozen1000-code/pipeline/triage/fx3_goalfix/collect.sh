#!/bin/bash
S='timeout 200 ssh -o ConnectTimeout=20 rss-fix-l4f.asia-southeast1-c.domino-514406'
cd "$(dirname "$0")"; mkdir -p res
$S 'B=gs://rss-frozen1000-sync/jobpool/out/v3f; for j in $(gcloud storage ls $B/ | sed "s#.*/v3f/##;s#/##"); do echo "@@ $j"; gcloud storage cat $B/$j/RESULT.md | sed -n 2p; gcloud storage cat $B/$j/summary.jsonl; done' > res/all.txt 2>/dev/null
