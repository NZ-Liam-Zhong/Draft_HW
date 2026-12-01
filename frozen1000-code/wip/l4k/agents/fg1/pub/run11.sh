#!/bin/bash
P=/home/test/rss/agents/fg1/pub
S=egoinfinity__77a9ce61eed145f58b82feb627697e8c
KIT_POOL=1 bash $P/publish_fix.sh $S $P/77a9/twin $P/77a9/goal/goal.json ${S}__fg1 > $P/77a9.log 2>&1; echo "rc=$?" >> $P/77a9.log
