#!/bin/bash
# up1.sh <sid> <fmt> <nas_path>: copy the files a render needs to gs://rss-frozen1000-sync/gallery_src/<sid>/
export CLOUDSDK_STORAGE_PROCESS_COUNT=1 CLOUDSDK_STORAGE_THREAD_COUNT=4
s=$1; f=$2; p=$3; B=gs://rss-frozen1000-sync/gallery_src/$s
if [ "$f" = rss ]; then
  nice -n 19 gsutil -q -m rsync -r -x '(^|.*/)run/.*|.*\.mp4$|(^|.*/)__pycache__/.*' "$p/twin" $B/twin
else
  for x in scene.usda task_definition.json; do [ -f "$p/$x" ] && nice -n 19 gsutil -q cp "$p/$x" $B/$x; done
  for d in deps original; do [ -d "$p/$d" ] && nice -n 19 gsutil -q -m rsync -r "$p/$d" $B/$d; done
fi && echo "$s ok" || echo "$s FAIL"
