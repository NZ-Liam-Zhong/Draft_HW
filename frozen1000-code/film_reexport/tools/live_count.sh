#!/bin/bash
# live_count.sh: progress of the ec82a535 deduped re-export (out/<sid>/LIVE markers over dedup_ec82/tiers.tsv)
cd ~/rss/film_reexport; B=gs://rss-frozen1000-sync/film_reexport
cut -f1 dedup_ec82/tiers.tsv | xargs -P6 -I{} sh -c 'm=$(gsutil cat '$B'/out/{}/LIVE 2>/dev/null | head -1); echo "{}	${m:-NONE}"' > dedup_ec82/live_markers.tsv
awk -F'\t' '{split($2,a," "); k=a[1]; if(k=="held:") k="held:"a[2]; if(k=="COSMETIC") k=($2~/robot_arm/)?"COSMETIC(robot_friction)":"COSMETIC"; print k}' dedup_ec82/live_markers.tsv | sort | uniq -c
