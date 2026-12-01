#!/bin/bash
# Until the dispatcher is back: copy queue.csv to D and C whenever it changes (what dispatch.py step 1 does).
Q=/home/test/rss_real2sim_pipeline/queue/queue.csv; last=""
while ! pgrep -f "[d]ispatch.py --queue" >/dev/null; do
  m=$(md5sum < $Q)
  if [ "$m" != "$last" ]; then
    ok=1; for h in rss-d-u rss-c-u; do scp -q $Q $h:rss/rss_real2sim_pipeline/queue/queue.csv 2>/dev/null || ok=0; done
    [ $ok = 1 ] && last=$m && echo "$(date +%T) queue.csv -> D, C"
  fi
  sleep 60
done
echo "$(date +%T) dispatcher running; qsync ends"
