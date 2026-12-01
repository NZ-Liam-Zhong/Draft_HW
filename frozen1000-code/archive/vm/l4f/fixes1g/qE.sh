#!/bin/bash
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
w; PK=isaac_pack_1n3.py CFGD=cfg1n ./pg1n.sh e1 egoinfinity__c1bce19b025e45d79f7c6de0636285ad | grep PILOT
echo QE_DONE
