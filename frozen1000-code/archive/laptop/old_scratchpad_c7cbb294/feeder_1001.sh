#!/bin/bash
R=~/rss; PY=$R/robosimstudio/.venv/bin/python
pkill -f "[f]eeder.py --round"; sleep 2
cd $R/rss_real2sim_pipeline/runner
setsid nohup $PY -u feeder.py --round 1001 --material rigid,granular,flexible --weights 2,1,1 --ready 4 >> $R/runner/feeder.out 2>&1 < /dev/null &
echo "$(date -u +%FT%TZ) feeder moved to round 1001 (round 1 exhausted)" >> $R/runner/feeder.out
