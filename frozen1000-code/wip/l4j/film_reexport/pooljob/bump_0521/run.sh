#!/bin/bash
# rebuild toolkit on b91c4766 pkg6 pipe (faeb6dd5), repost queued jobs, then publish same tarball as fixer kit
cd ~/rss/film_reexport; G=gs://rss-frozen1000-sync; I=$G/jobpool/inputs/film/toolkit; K=$G/film_reexport/kit
bash pooljob/bump_tk.sh --build
read N M < <(gsutil cat $I/LATEST)
gsutil -q cp $I/$N $I/MANIFEST_$M.txt $K/ && echo "$N $M" | gsutil -q cp - $K/LATEST && echo "KIT LATEST $N $M"
date -u +%FT%TZ DONE
