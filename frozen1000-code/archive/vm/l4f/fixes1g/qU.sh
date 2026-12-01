#!/bin/bash
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 25 ]; do sleep 30; done; }
until grep -q QT_DONE qT.out; do sleep 30; done
w; ./l1n.sh egoinfinity__GX011141_255317012516 ref_doab/goal.json twin_l2 l2ref
w; PK=isaac_pack_1n4.py CFGD=cfg1n ./pg1n.sh u1 egoinfinity__c06c78162f9647ff816a06505271573a | grep PILOT
echo QU_DONE
