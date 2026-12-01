#!/bin/bash
# fixer1ac queue B on l4h: packer 1ac (cd9a565b + other deformables re-written at release + must settle): bec580c8 then 8c34603b
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
export PK=isaac_pack_1ac.py
s=egoinfinity__bec580c84f284541a2bdf99997ce1c5b
w; CFGD=cfg1w_a ./pg1n.sh a1 $s | grep PILOT
[ -f $s/a1/goal.json ] && { w; ./l1n.sh $s a1/goal.json twin a1_l1s; }
echo Q1ACB_DONE
