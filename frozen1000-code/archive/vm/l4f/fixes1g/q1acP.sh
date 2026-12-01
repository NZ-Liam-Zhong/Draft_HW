#!/bin/bash
# fixer1ac queue P on l4h: bec580c8 packer 1ac3 + cfg1ac_e (raised 7 mm, live stock bags, settle 3..6 s), standalone L1 x2
cd ~/rss/fixes1g
export PK=isaac_pack_1ac3.py
s=egoinfinity__bec580c84f284541a2bdf99997ce1c5b
CFGD=cfg1ac_e ./pg1n.sh a5 $s | grep -o "PILOT_DONE.\{0,80\}\|\"gate\": [a-z]*"
if [ -f $s/a5/goal.json ]; then for k in 1 2; do ./l1n_1ac.sh $s a5/goal.json twin a5_l1s$k | grep -o "L1N.\{0,140\}"; done; fi
echo Q1ACP_DONE
