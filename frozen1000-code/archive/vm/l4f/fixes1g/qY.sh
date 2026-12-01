#!/bin/bash
# fixer1q queue 4 on l4h: after qV2, serial (1-min load < 30)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
until grep -q QV_DONE qV2.out; do sleep 30; done
w; PK=isaac_pack_1q2.py CFGD=cfg1q_w ./pg1n.sh w1 openaoe__raw_019fdbd0-1052-4d41-b956-89b9d005d93a_seg_1__t0000 | grep PILOT
echo QY_DONE
