#!/bin/bash
# fixer1ac queue C on l4h: packer 1ac on f36866f8 (twin_l2, cfg1w_c settle 3..6 s)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
export PK=isaac_pack_1ac.py
s=egoinfinity__f36866f85570478c99b916e5f4db2c24
w; TW=twin_l2 CFGD=cfg1w_c ./pg1n.sh a1 $s | grep PILOT
[ -f $s/a1/goal.json ] && { w; ./l1n.sh $s a1/goal.json twin_l2 a1_l1s; }
echo Q1ACC_DONE
