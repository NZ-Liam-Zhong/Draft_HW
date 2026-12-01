#!/bin/bash
# restart_worker.sh: restart this VM's batch_gap run worker (children are detached and keep running).
PAT='^\S*python\S* \S*isaac_doab/level2gap/batch_gap\.py run'
for p in $(pgrep -f "$PAT"); do kill $p; done
sleep 2
cd ~/rss/doab_level2gap
setsid nohup ~/rss/robosimstudio/.venv/bin/python ~/rss/isaac_doab/level2gap/batch_gap.py run --backfill --record --repeats 2 --stagger 30 --hours 72 >> fleet_run_$(hostname).log 2>&1 < /dev/null &
disown
