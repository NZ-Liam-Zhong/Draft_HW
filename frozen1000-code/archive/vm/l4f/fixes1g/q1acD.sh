#!/bin/bash
# fixer1ac queue D on l4h (after B): 8c34603b on packer 1acd (= 1ac + pen-point dump)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
until grep -q Q1ACB_DONE q1acB.out; do sleep 20; done
export PK=isaac_pack_1acd.py
w; CFGD=cfg1w_a ./pg1n.sh a1 egoinfinity__8c34603b0a7b428e915b277e776fe2e4 | grep PILOT
echo Q1ACD_DONE
