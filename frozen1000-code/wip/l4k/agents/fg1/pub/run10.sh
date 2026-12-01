#!/bin/bash
P=/home/test/rss/agents/fg1/pub
S=egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382
KIT_POOL=1 KIT_DRY=1 KIT_START=/home/test/rss/agents/fg1/stg/egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382/st/start_change bash $P/publish_fix.sh $S $P/6dd5/twin $P/6dd5/goal/goal.json ${S}__fg1 > $P/6dd5_dry.log 2>&1; echo "rc=$?" >> $P/6dd5_dry.log
