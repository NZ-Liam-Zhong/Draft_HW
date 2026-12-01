#!/bin/bash
# upload scene folders to the sync bucket, skipping backup folders (*.pre_*, _*, .DS_Store)
while IFS=$'\t' read -r src dst; do
  gcloud storage rsync -r -x '(^|.*/)(.*\.pre_[^/]*|_[^/]*|\.DS_Store)(/.*)?$' "$src" "gs://rss-frozen1000-sync/$dst" >/dev/null 2>&1 && echo "ok $dst" || echo "FAIL $dst"
done < "$1"
