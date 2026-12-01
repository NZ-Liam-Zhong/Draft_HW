#!/bin/bash
# fixer1n 2nd serial queue on l4h (stricter gate: 1-min load < 25)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 25 ]; do sleep 30; done; }
P=isaac_pack_1n4.py; mkdir -p cfg1n_t
echo '{"standing": true, "why": "fixer1n standing-pouch drape (approved tooling): the three bags stand mouth-up in the left bin"}' > cfg1n_t/egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2.json
w; PK=$P CFGD=cfg1n_t ./pg1n.sh t1 egoinfinity__5c4a7756929b483c8b1c59e1b05bf7ad | grep PILOT
w; PK=$P CFGD=cfg1n_t ./pg1n.sh t1 egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2 | grep PILOT
w; PK=$P CFGD=cfg1n_t ./pg1n.sh t1 egoinfinity__26552dadae204151bb50031b1eb9405b | grep PILOT
echo QT_DONE
