#!/bin/bash
# fixer1t queue 6 on l4h (after qT5; load < 36): 5c4a7756 roll r4 with packer 1t4 (mouth_roll filled part from item positions)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
until grep -q QT5_DONE qT5.out; do sleep 30; done
w; TW=twin_roll PK=isaac_pack_1t4.py CFGD=cfg1t_r ./pg1n.sh r4 egoinfinity__5c4a7756929b483c8b1c59e1b05bf7ad | grep PILOT
w; TW=twin_roll PK=isaac_pack_1t4.py CFGD=cfg1t_r3n ./pg1n.sh r4n egoinfinity__5c4a7756929b483c8b1c59e1b05bf7ad | grep PILOT
echo QT6_DONE
