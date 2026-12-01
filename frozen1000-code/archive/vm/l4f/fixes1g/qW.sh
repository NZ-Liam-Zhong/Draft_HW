#!/bin/bash
# fixer1q queue 2 on l4h: waits for qV, then serial (1-min load < 30)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
until grep -q QV_DONE qV.out; do sleep 30; done
w; PK=isaac_pack_1q.py CFGD=cfg1q_f ./pg1n.sh f1 egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382 | grep PILOT
echo QW_DONE
