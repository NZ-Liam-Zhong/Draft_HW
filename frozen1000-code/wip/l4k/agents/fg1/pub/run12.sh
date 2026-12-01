#!/bin/bash
# retry 6dd5 v6 KIT_POOL real publish until the stale v5 DRY job's kit claim is released (max ~4h)
P=/home/test/rss/agents/fg1/pub; S=egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382
for i in $(seq 1 24); do
  KIT_POOL=1 KIT_START=/home/test/rss/agents/fg1/stg/$S/st/start_change timeout 900 bash $P/publish_fix.sh $S $P/6dd5/twin $P/6dd5/goal/goal.json ${S}__fg1 > $P/6dd5_v6.log 2>&1; rc=$?
  echo "rc=$rc" >> $P/6dd5_v6.log
  grep -q "REFUSED: busy" $P/6dd5_v6.log || break
  sleep 600
done
