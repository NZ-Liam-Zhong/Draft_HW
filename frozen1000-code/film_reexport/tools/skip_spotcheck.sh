#!/bin/bash
# skip_spotcheck.sh <batch> <markers.tsv>: spot-check of SKIP_IDENTICAL scenes (coordinator 00:35Z): random 5% (min 3, all if fewer)
# of the batch's SKIP_IDENTICAL scenes get a real export + L1 as pool jobs (band 5, mode spot -> tools/spot_one.sh, marker out/<sid>/SPOT).
# markers.tsv = sid<TAB>LIVE marker (tools/live_count.sh writes dedup_ec82/live_markers.tsv). Selection (seed = batch) logged to
# film_reexport/physhash_log/<batch>/selection.txt. Any DIFFER creates tools_dist/SKIP_DISABLED (live_one stops skipping).
BATCH=$1; M=$2; R=~/rss/film_reexport; B=gs://rss-frozen1000-sync/film_reexport
grep -P '\tSKIP_IDENTICAL' $M | cut -f1 | sort > /tmp/skip_$BATCH.txt; N=$(wc -l < /tmp/skip_$BATCH.txt)
[ $N = 0 ] && { echo "batch $BATCH: 0 SKIP_IDENTICAL, nothing to spot-check"; exit 0; }
K=$(python3 -c "import math;print(min($N,max(3,math.ceil($N*0.05))))")
python3 -c "import random,sys;l=open('/tmp/skip_$BATCH.txt').read().split();random.seed('$BATCH');print('\n'.join(sorted(random.sample(l,$K))))" > /tmp/spot_$BATCH.txt
{ echo "batch $BATCH skip_identical $N spot $K seed=$BATCH $(date -u +%FT%TZ)"; cat /tmp/spot_$BATCH.txt; } | gsutil -q cp - $B/physhash_log/$BATCH/selection.txt
FR_BATCH=$BATCH bash $R/pooljob/film_queue.sh -p 5 spot $(cat /tmp/spot_$BATCH.txt)
