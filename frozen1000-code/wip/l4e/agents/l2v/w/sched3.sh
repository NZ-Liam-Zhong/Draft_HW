#!/bin/bash
# sched3.sh (flock single-instance): like sched.sh, but jobs.txt on fd 3, job stdin </dev/null, counts all own live job.sh (incl. orphans), skips jobs already running
W=/home/test/rss/agents/l2v/w; c=$(nproc)
exec 9>$W/sched.lock; flock -n 9 || { echo "$(date -u +%T) another scheduler holds lock, exit" >> $W/sched.log; exit 1; }
while read -u 3 arm sid k; do
  [ -z "$arm" ] && continue
  J=$W/jobs/${arm}_${sid}__g$k
  [ -f $J/run.out ] && grep -q JOBDONE $J/run.out && continue
  pgrep -f "$W/job.sh $arm $sid $k\$" >/dev/null && continue
  while :; do
    n=$(pgrep -fc "^bash $W/job.sh "); ld=$(cut -d' ' -f1 /proc/loadavg)
    if [ $n -lt 6 ] && awk -v l=$ld -v c=$c 'BEGIN{exit !(l<0.9*c)}'; then break; fi
    sleep 30
  done
  bash $W/job.sh $arm $sid $k </dev/null >/dev/null 2>&1 &
  echo "$(date -u +%T) launched $arm $sid $k pid $!" >> $W/sched.log
  sleep 90
done 3< $W/jobs.txt
while pgrep -f "^bash $W/job.sh " >/dev/null; do sleep 60; done
echo "$(date -u +%T) ALLDONE" >> $W/sched.log
