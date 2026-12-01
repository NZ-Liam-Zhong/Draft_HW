#!/bin/bash
# fixer1ac queue A on l4h: bec580c8 standalone L1 diagnostics (w2 goal; w3 goal without the stock-bag shapes)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
s=egoinfinity__bec580c84f284541a2bdf99997ce1c5b
w; ./l1n.sh $s w2/goal.json twin x1_w2l1
w; ./l1n.sh $s w3/goal_nostock_1ac.json twin x1_w3ns
echo Q1ACA_DONE
