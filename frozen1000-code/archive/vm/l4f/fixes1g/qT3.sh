#!/bin/bash
# fixer1t queue 3 on l4h (after qT2; load < 36)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
until grep -q QT2_DONE qT2.out; do sleep 30; done
w; PK=isaac_pack_1t3.py CFGD=cfg1t ./pg1n.sh i2 egoinfinity__bec580c84f284541a2bdf99997ce1c5b | grep PILOT
echo QT3_DONE
