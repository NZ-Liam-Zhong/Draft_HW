#!/bin/bash
S=$1
while pgrep -f "scripts/loop3.sh $S" >/dev/null; do sleep 30; done
rm -f $S/STOP
echo "=== loop4 started $(date +%T): deadline 2026-11-14T08:00Z" >> $S/loop.log
exec nice -n 19 $S/scripts/loop4.sh $S >> $S/loop.log 2>&1
