#!/bin/bash
# runs jobs.txt, at most 2 at once (each job also waits in l2g_capwait)
W=$HOME/rss/doab_level2gap/dev/l2op_sticky
while read sid k; do
  while [ $(jobs -rp | wc -l) -ge 2 ]; do sleep 30; done
  echo "$(date -u +%T) launch $sid g$k" >> $W/logs/sched.log
  bash $W/job.sh $sid $k & sleep 150
done < $W/jobs.txt
wait; echo "$(date -u +%T) ALLDONE" >> $W/logs/sched.log
