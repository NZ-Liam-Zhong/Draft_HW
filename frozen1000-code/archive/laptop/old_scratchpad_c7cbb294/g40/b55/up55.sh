#!/bin/bash
# up55.sh <sid> <nas path>: copy one released scene folder (minus run/logs/evidence/old versions/videos) to gs://rss-frozen1000-sync/gallery_src2/<sid>/
export CLOUDSDK_STORAGE_PROCESS_COUNT=1 CLOUDSDK_STORAGE_THREAD_COUNT=4
X='^(run|logs|evidence|measured_evidence|previews|gates|provenance|adjust_attempt|isaac\.pre[^/]*|twin\.pre[^/]*|twin\.bak[^/]*|isaac\.bak[^/]*)/.*|^twin/run/.*|.*\.(mp4|MP4|gz)$|(^|.*/)__pycache__/.*'
nice -n 19 gsutil -q -m rsync -r -x "$X" "$2" gs://rss-frozen1000-sync/gallery_src2/$1 && { echo ok | gsutil -q cp - gs://rss-frozen1000-sync/gallery_src2/_ready/$1; echo "$1 ok"; } || echo "$1 FAIL"
