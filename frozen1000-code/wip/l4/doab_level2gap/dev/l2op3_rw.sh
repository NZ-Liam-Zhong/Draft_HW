#!/bin/bash
# rw.sh PID: kill this VM's old batch_gap worker by PID (checked), start the new one detached
P=$1
ps -o args= -p $P | grep -q 'isaac_doab/level2gap/batch_gap.py run' && kill $P && sleep 2
cd ~/rss/doab_level2gap && setsid nohup ~/rss/robosimstudio/.venv/bin/python ~/rss/isaac_doab/level2gap/batch_gap.py run --backfill --record --repeats 2 --stagger 30 --hours 72 >> fleet_run_$(hostname).log 2>&1 < /dev/null &
