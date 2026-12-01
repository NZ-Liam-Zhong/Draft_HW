#!/bin/bash
# fixer1w queue 1 on l4h: release_settle pilots (packer isaac_pack_1w.py), sequential, load < 36
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
export PK=isaac_pack_1w.py
w; TW=twin_l2 CFGD=cfg1w_a ./pg1n.sh w1 egoinfinity__f36866f85570478c99b916e5f4db2c24 | grep PILOT
w; CFGD=cfg1w_a ./pg1n.sh w1 egoinfinity__c03acad4ef67418c87288feba57915d3 | grep PILOT
w; TW=twin_l2 CFGD=cfg1w_b ./pg1n.sh w2 egoinfinity__f36866f85570478c99b916e5f4db2c24 | grep PILOT
w; CFGD=cfg1w_a ./pg1n.sh w1 egoinfinity__bec580c84f284541a2bdf99997ce1c5b | grep PILOT
w; CFGD=cfg1w_a ./pg1n.sh w1 egoinfinity__8c34603b0a7b428e915b277e776fe2e4 | grep PILOT
echo QW1_DONE
