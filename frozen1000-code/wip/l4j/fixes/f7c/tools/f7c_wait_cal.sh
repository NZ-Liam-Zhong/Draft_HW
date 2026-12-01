#!/bin/bash
# wait until cal10gx has 6 CASE lines and cal11fd 8, or the processes exit
while true; do
  a=$(grep -c '^CASE' rt/cal/cal10gx.log); b=$(grep -c '^CASE' rt/cal/cal11fd.log); c=$(grep -c '^CASE' cal128/cant128.log)
  if ! kill -0 1126779 2>/dev/null && ! kill -0 1127712 2>/dev/null; then echo "both done $a $b $c"; exit; fi
  if [ $a -ge 6 ] && [ $b -ge 6 ]; then echo "enough $a $b $c"; exit; fi
  sleep 60
done
