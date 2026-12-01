#!/bin/bash
# fixer1q queue 5 on l4h: after qY, serial (1-min load < 30)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
until grep -q QY_DONE qY.out; do sleep 30; done
w; PK=isaac_pack_new.py CFGD=cfg1q_z ./pg1n.sh z1 egoinfinity__5c4a7756929b483c8b1c59e1b05bf7ad | grep PILOT
w; TW=twin_l2 PK=isaac_pack_new.py CFGD=cfg1q_z ./pg1n.sh z1 openaoe__raw_019ff0a1-d518-4f14-9aea-ec79f79e41c9_seg_1__t0193 | grep PILOT
echo QZ_DONE
