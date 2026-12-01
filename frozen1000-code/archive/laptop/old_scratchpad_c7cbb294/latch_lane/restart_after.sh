#!/bin/bash
# latch1 lane: restart the runner with an updated list.csv between two scenes (the runner reads the hints at start).
# Waits until scene <sid> has finished, stops the (then idle) latch1 runner, copies list.csv, un-hides held sources
# (sources/*/twin.hold -> twin), starts the runner, then (re)starts the laptop push and pull loops if not running.
# (loops are found by their exact 'bash ./x.sh' command line: pgrep -f also matched the launching shell)
# usage: restart_after.sh <scene_id that is running now>
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; R=/home/rss/latch1; sid=$1
until ssh -n -o BatchMode=yes rss-c-u "test -f $R/results/${sid}__codex/status.json" 2>/dev/null; do sleep 30; done
sleep 40   # the runner logs the finish, finds no source and goes idle
scp -q $S/latch_lane/list.csv rss-c-u:$R/list.csv
ssh -n -o BatchMode=yes rss-c-u "for p in \$(pgrep -f '[r]unner.py --retrofit $R/'); do kill \$p; done; sleep 5; pgrep -af '[r]unner.py --retrofit $R/' || echo stopped; for h in $R/sources/*/twin.hold; do [ -d \$h ] && mv \$h \${h%.hold}; done; bash $R/start.sh" 2>&1 | grep -v setlocale
cd $S
ps -eo args | grep -qE "^bash \./push_latch1\.sh" || { setsid nohup bash ./push_latch1.sh $S/latch_lane/list.csv 2 > push_latch1.out 2>&1 < /dev/null & }
ps -eo args | grep -qE "^bash \./pull_retrofits_latch1\.sh" || { setsid nohup bash ./pull_retrofits_latch1.sh loop > pull_latch1.out 2>&1 < /dev/null & }
echo "$(date +%T) latch1 runner restarted after $sid with the updated list; push + pull loops running"
