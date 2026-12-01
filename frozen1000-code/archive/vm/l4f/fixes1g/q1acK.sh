#!/bin/bash
# fixer1ac queue K on l4h: bec580c8 a3 standalone L1 repeats (robustness)
cd ~/rss/fixes1g
s=egoinfinity__bec580c84f284541a2bdf99997ce1c5b
for k in 2 3 4 5; do ./l1n_1ac.sh $s a3/goal.json twin a3_l1s$k | grep -o "L1N.\{0,140\}"; done
echo Q1ACK_DONE
