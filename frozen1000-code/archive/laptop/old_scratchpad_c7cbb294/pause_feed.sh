#!/bin/bash
R=~/rss
pkill -f "[f]eeder.py --round"; sleep 2
n=0; for j in $R/sources/*/job.json; do [ -e "$j" ] || continue; s=$(basename $(dirname $j))
  ls -d $R/results/${s}__* >/dev/null 2>&1 || { mv "$j" "$j.hold"; n=$((n+1)); }; done
ip=0; for d in $R/results/*/; do [ -f $d/status.json ] || ip=$((ip+1)); done
echo "$(hostname): feeder $(pgrep -fc '[f]eeder.py') | held back $n released clips | in progress $ip"
