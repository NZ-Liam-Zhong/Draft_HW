#!/bin/bash
# fixer1ac queue M on l4h: bec580c8 packer 1ac3 + cfg1ac_d (case_4 centred on stock_bag_11), standalone L1 x4
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
export PK=isaac_pack_1ac3.py
s=egoinfinity__bec580c84f284541a2bdf99997ce1c5b
w; CFGD=cfg1ac_d ./pg1n.sh a4 $s | grep PILOT
if [ -f $s/a4/goal.json ]; then for k in 1 2 3 4; do ./l1n_1ac.sh $s a4/goal.json twin a4_l1s$k | grep -o "L1N.\{0,140\}"; done; fi
echo Q1ACM_DONE
