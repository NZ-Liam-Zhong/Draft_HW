#!/bin/bash
# fixer1ac queue O on l4h: bec580c8 isolation on a2 (live mode) shapes: stock bags only; stock + packed bags (no case poses)
cd ~/rss/fixes1g
s=egoinfinity__bec580c84f284541a2bdf99997ce1c5b
./l1n_1ac.sh $s a2/goal_x_stock_1ac.json twin x3_stock | grep -o "L1N.\{0,100\}"
./l1n_1ac.sh $s a2/goal_x_stockbags_1ac.json twin x3_stockbags | grep -o "L1N.\{0,100\}"
echo Q1ACO_DONE
