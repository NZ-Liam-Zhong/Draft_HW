#!/bin/bash
# fixer1t queue on l4h (serial; 1-min load < 36; starts after qZ, so at most qS/qT/qU + this)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
until grep -q QZ_DONE qZ.out; do sleep 30; done
P=isaac_pack_1t2.py
w; PK=$P CFGD=cfg1t ./pg1n.sh v3 egoinfinity__c1bce19b025e45d79f7c6de0636285ad | grep PILOT
w; PK=$P CFGD=cfg1t ./pg1n.sh w2 openaoe__raw_019fdbd0-1052-4d41-b956-89b9d005d93a_seg_1__t0000 | grep PILOT
w; PK=$P CFGD=cfg1t ./pg1n.sh f2 egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382 | grep PILOT
echo QT1_DONE
