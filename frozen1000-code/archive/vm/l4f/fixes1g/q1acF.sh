#!/bin/bash
# fixer1ac queue F on l4h: f36866f8 on packer 1ac2 (+ all packed-bag strip poses into the goal); standalone L1 with the
# deployed level1.py and with level1_1actest.py (explicitly posed strips not re-placed by best fit)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
export PK=isaac_pack_1ac2.py
s=egoinfinity__f36866f85570478c99b916e5f4db2c24
w; TW=twin_l2 CFGD=cfg1w_c ./pg1n.sh a2 $s | grep PILOT
if [ -f $s/a2/goal.json ]; then
  ./l1n_1ac.sh $s a2/goal.json twin_l2 a2_l1s
  L1PY=level1_1actest.py ./l1n_1ac.sh $s a2/goal.json twin_l2 a2_l1t
fi
echo Q1ACF_DONE
