#!/bin/bash
# nas_upload.sh: NAS twin+isaac of non-film screw/clamp scenes -> gs://.../film_reexport/src/<sid>/ via l4h (laptop gcloud expired)
# sequential, one stream, niced (laptop thermal rule)
H=rss-fix-l4h.asia-southeast1-c.domino-514406; D=/mnt/nas/Finished_Scenes/Usable_Scenes_1278
while read -r S <&3; do
  ssh -n -o BatchMode=yes $H "gsutil -q stat gs://rss-frozen1000-sync/film_reexport/src/$S/UPLOADED" 2>/dev/null && { echo "skip $S"; continue; }
  [ -d "$D/$S/twin" ] || { echo "MISSING $S"; continue; }
  nice -n 19 tar czf - -C "$D/$S" --exclude='twin/run' --exclude='__pycache__' twin isaac | \
    ssh -o BatchMode=yes $H "set -e; W=~/rss/film_reexport/upl/$S; rm -rf \$W; mkdir -p \$W; tar xzf - -C \$W; gsutil -q -m rsync -r \$W gs://rss-frozen1000-sync/film_reexport/src/$S/; echo 'NAS Usable_Scenes_1278 copy $(date -u +%FT%TZ) (screw/clamp re-export)' | gsutil -q cp - gs://rss-frozen1000-sync/film_reexport/src/$S/NASCOPY; date -u +%FT%TZ | gsutil -q cp - gs://rss-frozen1000-sync/film_reexport/src/$S/UPLOADED; rm -rf \$W" && echo "ok $S" || echo "FAIL $S"
done 3< upload_order.txt
echo UPLOADDONE
