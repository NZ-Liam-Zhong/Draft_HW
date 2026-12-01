#!/bin/bash
# fixer1n queue D on l4h: triage ref-goal L1 on the accepted bundle for new rows (waits for load < 30, and for queue C to be past its pack)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
for s in egoinfinity__GX011141_255317012516 egoinfinity__c06c78162f9647ff816a06505271573a egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e; do w; ./l1n.sh $s ref_doab/goal.json twin ref1n; done
echo QD_DONE
