#!/bin/bash
R=~/rss
pkill -f "[f]eeder.py --round"; sleep 2
n=0; for j in $R/sources/*/job.json; do [ -e "$j" ] || continue; s=$(basename $(dirname $j))
  ls -d $R/results/${s}__* >/dev/null 2>&1 || { mv "$j" "$j.hold"; n=$((n+1)); echo "held $s"; }; done
echo "$(date -u +%FT%TZ) feeder stopped (user: no more plate pick-place); held $n released clips" | tee -a $R/runner/feeder.out
