#!/bin/bash
# fixer1ac queue L on l4h (after K): f36866f8 packer 1ac4 + cfg1ac_c (strips_as_level1), standalone L1 x2 (deployed level1.py)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
until grep -q Q1ACK_DONE q1acK.out; do sleep 20; done
export PK=isaac_pack_1ac4.py
s=egoinfinity__f36866f85570478c99b916e5f4db2c24
w; TW=twin_l2 CFGD=cfg1ac_c ./pg1n.sh a3 $s | grep PILOT
if [ -f $s/a3/goal.json ]; then for k in 1 2; do ./l1n_1ac.sh $s a3/goal.json twin_l2 a3_l1s$k | grep -o "L1N.\{0,140\}"; done; fi
echo Q1ACL_DONE
