#!/bin/bash
P=/home/test/rss/agents/fg1/pub
while kill -0 1368351 2>/dev/null; do sleep 60; done
S=egoinfinity__8c34603b0a7b428e915b277e776fe2e4
bash $P/publish_fix.sh $S $P/8c34/tt/twin $P/8c34/goal/goal_used.json ${S}__fg1 > $P/8c34.log 2>&1; echo "rc=$?" >> $P/8c34.log
