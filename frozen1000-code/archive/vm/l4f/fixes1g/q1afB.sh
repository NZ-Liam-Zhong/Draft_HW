#!/bin/bash
# fixer1af queue B on l4h: 8c34603b packer 1ac3 + cfg1af_c/_d (ziplock_bag_3 lowered 25/30 mm)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
export PK=isaac_pack_1ac3.py
s=egoinfinity__8c34603b0a7b428e915b277e776fe2e4
w; CFGD=cfg1af_c ./pg1n.sh f3 $s | grep PILOT
w; CFGD=cfg1af_d ./pg1n.sh f4 $s | grep PILOT
echo Q1AFB_DONE
