#!/bin/bash
P=/home/test/rss/agents/fg1/pub; S=egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8
FR_EXPORT_MOD=fr_filmres FR_FILMRES_EDGE=0.0045 FR_FILMRES_MATCH=pouch KIT_POOL=1 KIT_DRY=1 timeout 900 bash $P/publish_fix.sh $S $P/39fc/twin $P/39fc/goal/goal.json ${S}__fg1 > $P/39fc_dry.log 2>&1; echo "rc=$?" >> $P/39fc_dry.log
