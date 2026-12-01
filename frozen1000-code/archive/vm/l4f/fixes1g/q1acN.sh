#!/bin/bash
# fixer1ac queue N on l4h: f36866f8 a2 (packer 1ac2) standalone L1 repeats with level1_1actest.py (posed strips kept)
cd ~/rss/fixes1g
s=egoinfinity__f36866f85570478c99b916e5f4db2c24
for k in 2 3 4; do L1PY=level1_1actest.py ./l1n_1ac.sh $s a2/goal.json twin_l2 a2_l1t$k | grep -o "L1N.\{0,140\}"; done
echo Q1ACN_DONE
