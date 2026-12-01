#!/bin/bash
# laptop: every 3 min, prep on l4k the scenes whose uploads are all done (and not yet prepped)
cd /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/m34
touch prepped.txt
while true; do
  ready=$(python3 - <<'PY'
import collections
need=collections.Counter(l.split('\t')[1].strip() for l in open('uploads.tsv') if l.strip())
ok=collections.Counter(l.split()[1] for l in open('upload.log') if l.startswith(('ok ','skip ')))
done=set(open('prepped.txt').read().split())
print(','.join(k for k in need if ok[k]>=need[k] and k not in done and k!='0ebed0ea016d4819a9b14222c9d2e3db'))
PY
)
  if [ -n "$ready" ]; then
    out=$(timeout 3000 gcloud compute ssh rss-fix-l4k --project domino-514406 --zone asia-southeast1-c --command "cd ~/rss/m34 && ~/rss/robosimstudio/.venv/bin/python prep_m34.py --only $ready --workers 3" 2>/dev/null)
    echo "$(date -u +%FT%TZ) $out" >> prep_loop.log
    echo "$out" | awk '/ ok | skipped/{sub("egoinfinity__","",$1); print $1}' >> prepped.txt
  fi
  if grep -q ALLDONE upload.log && [ -z "$ready" ]; then echo "$(date -u +%FT%TZ) all prepped" >> prep_loop.log; break; fi
  sleep 180
done
