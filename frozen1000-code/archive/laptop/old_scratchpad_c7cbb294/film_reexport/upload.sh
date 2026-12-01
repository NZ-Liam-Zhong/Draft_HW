#!/bin/bash
# upload one scene's shipped isaac/ + twin/ to gs://rss-frozen1000-sync/film_reexport/src/<sid>/ (read-only sources)
S=$1; P=$2; D=gs://rss-frozen1000-sync/film_reexport/src/$S
gsutil -q stat $D/UPLOADED 2>/dev/null && { echo "$S skip"; exit 0; }
if grep -qxF "$S" sample_ids.txt; then
  gsutil -q -o "GSUtil:parallel_process_count=1" -o "GSUtil:parallel_thread_count=4" -m cp -r gs://rss-frozen1000-sync/to_gcp/doability/$S/isaac gs://rss-frozen1000-sync/to_gcp/doability/$S/twin $D/ || { echo "$S FAIL"; exit 1; }
else
  [ -d "$P/twin" ] && [ -d "$P/isaac" ] || { echo "$S MISSING"; exit 1; }
  gsutil -q -o "GSUtil:parallel_process_count=1" -o "GSUtil:parallel_thread_count=4" -m cp -r "$P/isaac" "$P/twin" $D/ || { echo "$S FAIL"; exit 1; }
fi
echo ok | gsutil -q cp - $D/UPLOADED; echo "$S ok"
