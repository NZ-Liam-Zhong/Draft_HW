#!/bin/bash
# fixer1w queue 4 on l4h (after qW3): packer 1w3 (= 1w2 + other deformables settled shapes into the goal)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
until grep -q QW3_DONE qW3.out; do sleep 20; done
export PK=isaac_pack_1w3.py
w; TW=twin_l2 CFGD=cfg1w_b ./pg1n.sh w5 egoinfinity__f36866f85570478c99b916e5f4db2c24 | grep PILOT
w; CFGD=cfg1w_a ./pg1n.sh w3 egoinfinity__c03acad4ef67418c87288feba57915d3 | grep PILOT
echo QW4_DONE
