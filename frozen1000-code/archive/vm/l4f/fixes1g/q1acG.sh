#!/bin/bash
# fixer1ac queue G on l4h: 8c34603b packer 1ac2 + cfg1ac_a (bags 3/4 raised onto the wrappers), standalone L1
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
export PK=isaac_pack_1ac2.py
s=egoinfinity__8c34603b0a7b428e915b277e776fe2e4
w; CFGD=cfg1ac_a ./pg1n.sh a2 $s | grep PILOT
[ -f $s/a2/goal.json ] && ./l1n_1ac.sh $s a2/goal.json twin a2_l1s
echo Q1ACG_DONE
