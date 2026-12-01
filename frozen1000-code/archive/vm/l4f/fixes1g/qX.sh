#!/bin/bash
# fixer1q queue 3 on l4h: after qW, serial (1-min load < 30)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
until grep -q QW_DONE qW.out; do sleep 30; done
w; PK=isaac_pack_new.py ./pg1n.sh x1 egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e | grep PILOT
echo QX_DONE
