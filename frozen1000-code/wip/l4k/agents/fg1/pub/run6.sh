#!/bin/bash
P=/home/test/rss/agents/fg1/pub
S=egoinfinity__raw_88898040dccf
bash $P/publish_fix.sh $S $P/r888/twin $P/r888/goal/goal.json ${S}__fg1 > $P/r888_r6.log 2>&1; echo "rc=$?" >> $P/r888_r6.log
