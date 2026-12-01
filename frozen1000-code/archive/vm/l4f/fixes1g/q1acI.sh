#!/bin/bash
# fixer1ac queue I on l4h (after H): 8c34603b packer 1ac2d (diag) + cfg1ac_b (bags 3/4 raised 8 mm and +30 mm x, wholly on their wrappers)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
until grep -q Q1ACH_DONE q1acH.out; do sleep 20; done
export PK=isaac_pack_1ac2d.py
s=egoinfinity__8c34603b0a7b428e915b277e776fe2e4
w; CFGD=cfg1ac_b ./pg1n.sh a3 $s | grep PILOT
[ -f $s/a3/goal.json ] && ./l1n_1ac.sh $s a3/goal.json twin a3_l1s
echo Q1ACI_DONE
