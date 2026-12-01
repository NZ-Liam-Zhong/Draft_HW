#!/bin/bash
# fixer1af queue A on l4h: 8c34603b packer 1ac3 + cfg1af_a/_b (ziplock_bag_3 lowered 10/20 mm toward the box settled height)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
export PK=isaac_pack_1ac3.py
s=egoinfinity__8c34603b0a7b428e915b277e776fe2e4
w; CFGD=cfg1af_a ./pg1n.sh f1 $s | grep PILOT
w; CFGD=cfg1af_b ./pg1n.sh f2 $s | grep PILOT
echo Q1AFA_DONE
