#!/bin/bash
# C pilot (as rss): drain-restart so the runner loads the previous-attempts brief code (2026-11-06), then release the
# 4 parked fresh rebuilds (job.json.pending -> job.json.hold; the feeder releases them) only after the restart.
bash ~/rss/runner/drain_restart_c.sh
sleep 30
for d in ~/rss/sources/*/; do [ -e $d/job.json.pending ] && mv $d/job.json.pending $d/job.json.hold && echo "released $(basename $d)"; done
