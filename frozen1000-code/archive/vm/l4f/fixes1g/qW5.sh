#!/bin/bash
# fixer1w queue 5 on l4h: c03acad4 w3 standalone L1; bec580c8 w3 on 1w3 (+ standalone L1 if gate); f36866 w6 (settle min 3 s)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
export PK=isaac_pack_1w3.py
w; ./l1n.sh egoinfinity__c03acad4ef67418c87288feba57915d3 w3/goal.json twin w3_l1a
w; CFGD=cfg1w_a ./pg1n.sh w3 egoinfinity__bec580c84f284541a2bdf99997ce1c5b | grep PILOT
s=egoinfinity__bec580c84f284541a2bdf99997ce1c5b; [ -f $s/w3/goal.json ] && { w; ./l1n.sh $s w3/goal.json twin w3_l1a; }
w; TW=twin_l2 CFGD=cfg1w_c ./pg1n.sh w6 egoinfinity__f36866f85570478c99b916e5f4db2c24 | grep PILOT
echo QW5_DONE
