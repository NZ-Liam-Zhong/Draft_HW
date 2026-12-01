#!/bin/bash
# fixer1ac queue H on l4h (after G): bec580c8 packer 1ac2 + cfg1ac_a (cases raised 7 mm onto the stock-bag layer), standalone L1
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
until grep -q Q1ACG_DONE q1acG.out; do sleep 20; done
export PK=isaac_pack_1ac2.py
s=egoinfinity__bec580c84f284541a2bdf99997ce1c5b
w; CFGD=cfg1ac_a ./pg1n.sh a2 $s | grep PILOT
[ -f $s/a2/goal.json ] && ./l1n_1ac.sh $s a2/goal.json twin a2_l1s
echo Q1ACH_DONE
