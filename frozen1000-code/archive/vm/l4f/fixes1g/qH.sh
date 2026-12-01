#!/bin/bash
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
mkdir -p cfg1n_h; S=egoinfinity__c03acad4ef67418c87288feba57915d3
echo '{"clear_m": 0.0045, "why": "fixer1n: bag_1 film read 13 points inside case_1 at L1 goal application with the default 3 mm start clearance"}' > cfg1n_h/$S.json
w; PK=isaac_pack_1n3.py CFGD=cfg1n_h ./pg1n.sh h1 $S | grep PILOT
echo QH_DONE
