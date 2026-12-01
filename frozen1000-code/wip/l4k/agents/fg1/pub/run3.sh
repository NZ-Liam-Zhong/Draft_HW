#!/bin/bash
P=/home/test/rss/agents/fg1/pub
bash $P/publish_fix.sh egoinfinity__63eb4b3d1b224170875c80fcc2c32a33 $P/63eb/twin $P/63eb/goal/goal.json egoinfinity__63eb4b3d1b224170875c80fcc2c32a33__fg1 > $P/63eb_r3.log 2>&1; echo "rc=$?" >> $P/63eb_r3.log
bash $P/publish_fix.sh egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e $P/61ff/twin $P/61ff/goal/goal.json egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e__fg1 > $P/61ff_r3.log 2>&1; echo "rc=$?" >> $P/61ff_r3.log
