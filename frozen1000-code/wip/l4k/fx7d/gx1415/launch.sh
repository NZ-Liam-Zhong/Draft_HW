#!/bin/bash
cd ~/rss/fx7d/gx1415
while ps -p $(cat l1/chain.pid) >/dev/null 2>&1; do sleep 30; done
nohup ./lane.sh lane1.txt > lane1.out 2>&1 & echo $! > lane1.pid
nohup ./lane.sh lane2.txt > lane2.out 2>&1 & echo $! > lane2.pid
