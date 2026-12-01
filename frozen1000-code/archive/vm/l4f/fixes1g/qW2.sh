#!/bin/bash
# fixer1w queue 2 on l4h (after qW1): packer 1w2 (= 1w + PhysX poses written to USD before release), f36866f8 both cfgs, c03acad4
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
until grep -q QW1_DONE qW1.out; do sleep 20; done
export PK=isaac_pack_1w2.py
w; TW=twin_l2 CFGD=cfg1w_a ./pg1n.sh w3 egoinfinity__f36866f85570478c99b916e5f4db2c24 | grep PILOT
w; TW=twin_l2 CFGD=cfg1w_b ./pg1n.sh w4 egoinfinity__f36866f85570478c99b916e5f4db2c24 | grep PILOT
w; CFGD=cfg1w_a ./pg1n.sh w2 egoinfinity__c03acad4ef67418c87288feba57915d3 | grep PILOT
echo QW2_DONE
