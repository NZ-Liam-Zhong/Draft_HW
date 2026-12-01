#!/bin/bash
# fixer1w queue 3 on l4h (after qW2): packer 1w2 on bec580c8, 8c34603b
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
until grep -q QW2_DONE qW2.out; do sleep 20; done
export PK=isaac_pack_1w2.py
w; CFGD=cfg1w_a ./pg1n.sh w2 egoinfinity__bec580c84f284541a2bdf99997ce1c5b | grep PILOT
w; CFGD=cfg1w_a ./pg1n.sh w2 egoinfinity__8c34603b0a7b428e915b277e776fe2e4 | grep PILOT
echo QW3_DONE
