#!/bin/bash
P=/home/test/rss/agents/fg1/pub
S=egoinfinity__GX011507_26a25e1d2475
KIT_POOL=1 KIT_DRY=1 KIT_START=/home/test/rss/agents/fg1/stg/$S/st/start_change bash $P/publish_fix.sh $S $P/gx/twin $P/gx/goal/goal.json ${S}__fg1 > $P/gx_dry6.log 2>&1; echo "rc=$?" >> $P/gx_dry6.log
