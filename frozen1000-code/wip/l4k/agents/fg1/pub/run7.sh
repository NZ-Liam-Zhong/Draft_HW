#!/bin/bash
P=/home/test/rss/agents/fg1/pub
S=egoinfinity__0953fb97671041ea9812240ea6561265
bash $P/publish_fix.sh $S $P/0953/twin $P/0953/goal/goal.json ${S}__fg1 > $P/0953.log 2>&1; echo "rc=$?" >> $P/0953.log
