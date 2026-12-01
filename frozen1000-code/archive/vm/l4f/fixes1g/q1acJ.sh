#!/bin/bash
# fixer1ac queue J on l4h (after I): bec580c8 packer 1ac3 + cfg1ac_c (raised 7 mm, other deformables at export start), standalone L1
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
until grep -q Q1ACI_DONE q1acI.out; do sleep 20; done
export PK=isaac_pack_1ac3.py
s=egoinfinity__bec580c84f284541a2bdf99997ce1c5b
w; CFGD=cfg1ac_c ./pg1n.sh a3 $s | grep PILOT
[ -f $s/a3/goal.json ] && ./l1n_1ac.sh $s a3/goal.json twin a3_l1s
echo Q1ACJ_DONE
