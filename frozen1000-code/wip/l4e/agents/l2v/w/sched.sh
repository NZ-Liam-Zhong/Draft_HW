#!/bin/bash
# sched.sh: run jobs.txt (ARM SID K per line) with <= 6 concurrent own jobs; start only while load1 < 0.9 x cores
W=/home/test/rss/agents/l2v/w; c=$(nproc)
while read arm sid k; do
  [ -z "$arm" ] && continue
  [ -f $W/jobs/${arm}_${sid}__g$k/run.out ] && grep -q JOBDONE $W/jobs/${arm}_${sid}__g$k/run.out && continue
  while :; do
    n=$(jobs -rp | wc -l); ld=$(cut -d' ' -f1 /proc/loadavg)
    if [ $n -lt 6 ] && awk -v l=$ld -v c=$c 'BEGIN{exit !(l<0.9*c)}'; then break; fi
    sleep 30
  done
  bash $W/job.sh $arm $sid $k &
  echo "$(date -u +%T) launched $arm $sid $k pid $!" >> $W/sched.log
  sleep 90
done < $W/jobs.txt
wait
echo "$(date -u +%T) ALLDONE" >> $W/sched.log
