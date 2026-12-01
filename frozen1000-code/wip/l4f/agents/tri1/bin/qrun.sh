#!/bin/bash
# queue runner: lines "<sid> <outname> [goal]" in /tmp/tri1/queue.txt; max $MAXJ concurrent; results -> /tmp/tri1/q_results.txt
Q=/tmp/tri1/queue.txt; D=/tmp/tri1/queue.done; MAXJ=${MAXJ:-4}; touch $Q $D
while [ ! -f /tmp/tri1/QSTOP ]; do
  n=$(pgrep -f "python.real .*level1.py.*/tmp/tri1/runs" | wc -l)
  line=$(grep -vxF -f $D $Q | head -1)
  if [ -n "$line" ] && [ $n -lt $MAXJ ] && [ $(cut -d. -f1 /proc/loadavg) -lt 36 ]; then
    echo "$line" >> $D
    ( ~/rss/agents/tri1/bin/runl1.sh $line >> /tmp/tri1/q_results.txt 2>&1 ) &
    sleep 5
  else sleep 15; fi
done
