#!/bin/bash
# exits on the next event: 389 done, rest milestone, problem line in feeder2.log, feeder2 gone
cd "$(dirname "$0")"
R=~/Desktop/doability_l1_rest_results.csv
st=watch.state; [ -f $st ] || echo "0 0 0" > $st
read off ms f389 < $st
while true; do
  n=$(cut -d, -f1 $R | sort -u | grep -cxFf <(tail -n +2 ~/Desktop/doability_l1_rest.csv | cut -d, -f1)); d=$(wc -l < done.txt); L=$(wc -l < feeder2.log)
  new=$(tail -n +$((off+1)) feeder2.log | grep -E "requeue|infra|launch fail|HELD|refresh error|ssh fail" )
  ev=""
  [ -n "$new" ] && ev="PROBLEM: $new"
  [ "$f389" = 0 ] && [ "$d" -ge 387 ] && { ev="$ev 389-DONE"; f389=1; }
  for m in 120 240 360 479; do [ "$n" -ge $m ] && [ "$ms" -lt $m ] && { ev="$ev MILESTONE $m/479"; ms=$m; }; done
  pgrep -xf "python3 feeder2.py" >/dev/null || ev="$ev FEEDER2 GONE"
  if [ -n "$ev" ]; then echo "$L $ms $f389" > $st; echo "$(date +%T) $ev"; echo "rest rows $n, 389 done $d"; exit 0; fi
  sleep 60
done
