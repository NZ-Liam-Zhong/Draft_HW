#!/bin/bash
cd ~/rss
for s in $(cat l1_rerun2.txt); do mkdir -p doab_level1_old; [ -d doab_level1/$s ] && mv doab_level1/$s doab_level1_old/$s.$(date +%H%M); rm -rf robosimstudio/examples/live/twins/${s}__level1; done
(setsid nohup ~/rss/robosimstudio/.venv/bin/python dqq.py l1_rerun2.txt --keys ~/.claude-rss/k1.env --slots 5 --port-base 8361 --minutes 30 --level level1 > dqq_l1_rerun2.log 2>&1 < /dev/null &)
sleep 3; head -5 dqq_l1_rerun2.log
