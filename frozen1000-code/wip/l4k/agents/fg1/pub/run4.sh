#!/bin/bash
P=/home/test/rss/agents/fg1/pub
while kill -0 1350150 2>/dev/null; do sleep 60; done
S=egoinfinity__raw_88898040dccf
bash $P/publish_fix.sh $S $P/r888/twin $P/r888/goal/goal.json $S > $P/r888.log 2>&1; echo "rc=$?" >> $P/r888.log
