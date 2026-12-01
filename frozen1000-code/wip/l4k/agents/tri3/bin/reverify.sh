#!/bin/bash
# reverify.sh <sid>: bundle = film out isaac (or src) + src twin overlaid with fixes_staged/<sid>/staged_twin/*, goal = goal_used.json + all .npy at fixes_staged/<sid>/ top level
S=$1; B=gs://rss-frozen1000-sync; FS=$B/fixes_staged/$S; D=/home/test/rss/agents/tri3/work/$S/rv
rm -rf $D; /home/test/rss/agents/tri3/bin/prep.sh $S rv >/dev/null; cd $D
if gsutil -q ls $FS/staged_twin/ >/dev/null 2>&1; then gsutil -q -m cp $FS/staged_twin/* twin/; echo "staged_twin overlaid: $(gsutil ls $FS/staged_twin/ | xargs -n1 basename | tr '\n' ' ')"; fi
gsutil -q cp $FS/goal_used.json goal/goal.json
gsutil -q -m cp "$FS/*.npy" goal/ 2>/dev/null
for f in $(grep -o '"file": *"[^"]*"' goal/goal.json | sed 's/.*"\([^"]*\)"$/\1/'); do [ -f goal/$f ] || echo "MISSING goal file $f"; done
md5sum isaac/scene.usda twin/task.json goal/*
/home/test/rss/agents/tri3/bin/mkjob.sh $S rv $D | tail -1
