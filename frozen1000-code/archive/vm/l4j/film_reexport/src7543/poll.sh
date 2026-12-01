#!/bin/bash
# waits for laptop NAS upload of egoinfinity__raw_7543ceeac700 in src_from_nas/, copies to src/<sid>/ + UPLOADED, posts relay to tri6 in OUT.md
S=egoinfinity__raw_7543ceeac700; B=gs://rss-frozen1000-sync/film_reexport; OUT=/home/test/rss/agents/film/OUT.md
prev=""
for i in $(seq 1 144); do   # 5 min x 12 h
  cur=$(gsutil ls -l "$B/src_from_nas/$S/**" 2>/dev/null | grep -v TOTAL | md5sum | cut -c1-8)
  have=$(gsutil ls "$B/src_from_nas/$S/twin/scene.py" "$B/src_from_nas/$S/isaac/scene.usda" 2>/dev/null | wc -l)
  echo "$(date -u +%FT%TZ) have=$have list=$cur"
  if [ "$have" = 2 ] && [ "$cur" = "$prev" ]; then
    gsutil -q stat "$B/src/$S/UPLOADED" && { echo "src already UPLOADED, stop"; exit 0; }
    gsutil -q -m cp -r "$B/src_from_nas/$S/twin" "$B/src_from_nas/$S/isaac" "$B/src/$S/" || { echo copy failed; exit 2; }
    m=$(gsutil cat "$B/src/$S/twin/scene.py" | md5sum | cut -c1-8); n=$(gsutil ls "$B/src/$S/**" | wc -l)
    echo "ok copied from src_from_nas $(date -u +%FT%TZ) scene.py md5 $m ($n objects, shipped NAS bundle)" | gsutil -q cp - "$B/src/$S/UPLOADED"
    printf '\n## %s REQUEST: relay to tri6\nraw_7543ceeac700 film src is up: %s/src/%s/ {twin/, isaac/, UPLOADED} = shipped NAS bundle (scene.py md5 %s, %s objects). Kit v7 publish_fix.sh can use it as base now.\n' "$(date -u +%FT%H:%MZ)" "$B" "$S" "$m" "$n" >> $OUT
    echo done; exit 0
  fi
  prev=$cur; sleep 300
done
echo timeout
