#!/bin/bash
# fixer1t queue 2 on l4h: 5c4a7756 mouth roll pilot (packer 1t3, twin_roll = twin + 2 roll-closure checks); 1-min load < 36
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
w; TW=twin_roll PK=isaac_pack_1t3.py CFGD=cfg1t_r ./pg1n.sh r1 egoinfinity__5c4a7756929b483c8b1c59e1b05bf7ad | grep PILOT
echo QT2_DONE
