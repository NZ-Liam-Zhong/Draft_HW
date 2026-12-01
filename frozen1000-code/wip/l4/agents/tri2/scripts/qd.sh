#!/bin/bash
# queue daemon: runs lines of work/queue.txt ("base goal out [twin]") with at most $(cat work/slots) concurrent jobs.
cd ~/rss/agents/tri2; touch work/queue.txt work/queue.started
while [ ! -f work/qd.stop ]; do
  N=$(cat work/slots 2>/dev/null || echo 2)
  RUN=$(pgrep -f "agents/tri2/scripts/l1run.sh" | wc -l)
  LOAD=$(cut -d' ' -f1 /proc/loadavg | cut -d. -f1)
  if [ $RUN -lt $N ] && [ $LOAD -lt 18 ]; then
    L=$(grep -vxF -f work/queue.started work/queue.txt | grep . | head -1)
    if [ -n "$L" ]; then echo "$L" >> work/queue.started; echo "$(date -u +%H:%M:%S) start $L" >> work/qd.log
      nohup scripts/qrun.sh $L > /dev/null 2>&1 & sleep 20; continue; fi
  fi
  sleep 10
done
