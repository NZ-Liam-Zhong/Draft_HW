#!/bin/bash
# fixer1w queue 6 on l4h (after qW5): 8c34603b w3 on 1w3
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
until grep -q QW5_DONE qW5.out; do sleep 20; done
export PK=isaac_pack_1w3.py
w; CFGD=cfg1w_a ./pg1n.sh w3 egoinfinity__8c34603b0a7b428e915b277e776fe2e4 | grep PILOT
echo QW6_DONE
