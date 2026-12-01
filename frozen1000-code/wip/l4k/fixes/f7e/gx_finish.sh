#!/bin/bash
# wait for orphaned GX011574 live run (PID 3395532), then run fix (and live again if it OOMed) via one-scene list
while kill -0 3395532 2>/dev/null; do sleep 20; done
echo egoinfinity__GX011574_5ebbae78be99 > gx_only.txt
./mcmp_retry.sh $PWD/gx_only.txt
