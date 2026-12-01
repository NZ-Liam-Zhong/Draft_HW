#!/bin/bash
P=/home/test/rss/agents/fg1/pub
S=egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2
while kill -0 2005821 2>/dev/null; do sleep 60; done
bash $P/publish_fix.sh $S $P/b9f2/twin $P/b9f2/goal/goal.json ${S}__fg1 > $P/b9f2.log 2>&1; echo "rc=$?" >> $P/b9f2.log
