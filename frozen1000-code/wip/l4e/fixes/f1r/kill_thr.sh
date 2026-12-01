#!/bin/bash
# kill only fixer-1r thr runs (args contain f1r/h2 or f1r/thr or thr632/graphs from my runner)
for pat in "thr_v2.sh" "bash -c run1" "dev/thr632/graphs" "fixes/f1r/thr/root" "fixes/f1r/h2/rss"; do
  for p in $(pgrep -f -- "$pat"); do [ "$p" != "$$" ] && [ "$p" != "$PPID" ] && kill "$p" 2>/dev/null; done
done
sleep 4
for pat in "fixes/f1r/thr/root" "fixes/f1r/h2/rss"; do
  for p in $(pgrep -f -- "$pat"); do [ "$p" != "$$" ] && kill -9 "$p" 2>/dev/null; done
done
ps -eo pid,args | grep -c "fixes/f1r/[t]hr/root"
