#!/bin/bash
# L2g: remove the l4d dev HOLD once the 1-min load stayed < 1.2 x cores on two checks 60 s apart (coordinator 2026-11-14)
D=~/rss/doab_level2gap/dev/.l2g_cap; c=$(nproc); ok=0
while [ -e $D/HOLD ]; do
  l=$(cut -d" " -f1 /proc/loadavg)
  if awk -v l=$l -v c=$c "BEGIN{exit !(l<1.2*c)}"; then ok=$((ok+1)); else ok=0; fi
  [ $ok -ge 2 ] && { mv $D/HOLD $D/HOLD.removed_$(date -u +%H%MZ); echo "removed at load $l $(date -u +%H:%MZ)"; break; }
  sleep 60
done
