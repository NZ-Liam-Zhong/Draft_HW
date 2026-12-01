#!/bin/bash
# upload one source: $1 path, $2 sid -> gs://rss-frozen1000-sync/to_gcp/m34_src/<sid>/<basename>
export CLOUDSDK_STORAGE_PROCESS_COUNT=1 CLOUDSDK_STORAGE_THREAD_COUNT=4
dst="gs://rss-frozen1000-sync/to_gcp/m34_src/$2/$(basename "$1")"
if gsutil -q stat "$dst" 2>/dev/null; then echo "skip $2 $(basename "$1")"; exit 0; fi
nice -n 19 gsutil -q -o GSUtil:parallel_process_count=1 -o GSUtil:parallel_thread_count=4 cp "$1" "$dst" && echo "ok $2 $(basename "$1")" || echo "FAIL $2 $1"
