#!/bin/bash
# fixer1q queue on l4h (serial; 1-min load < 30)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
w; PK=isaac_pack_1n4.py CFGD=cfg1q_v ./pg1n.sh v2 egoinfinity__c1bce19b025e45d79f7c6de0636285ad | grep PILOT
echo QV_DONE
