#!/bin/bash
src="$1"; dst="$2"
export CLOUDSDK_STORAGE_PROCESS_COUNT=1 CLOUDSDK_STORAGE_THREAD_COUNT=4
gcloud storage rsync -r -x '(^|.*/)(.*\.pre_[^/]*|_[^/]*|\.DS_Store)(/.*)?$' "$src" "gs://rss-frozen1000-sync/$dst" >/dev/null 2>&1 && echo "ok ${dst##*/}" || echo "FAIL ${dst##*/}"
