#!/bin/bash
# latch1 lane on E: stop the lane's runner and the pages of its unfinished scenes (only this lane's: --retrofit /home/rss/latch1/).
T=/home/rss/latch1
tree() { for c in $(pgrep -P $1); do tree $c; done; echo $1; }
pids=""; for q in $(pgrep -f "[r]unner.py --retrofit $T/"); do pids="$pids $(tree $q)"; done
[ -z "$pids" ] && echo "latch1 E runner not running"
[ -n "$pids" ] && { kill -TERM $pids 2>/dev/null; sleep 10; kill -KILL $pids 2>/dev/null; echo "stopped runner ($(echo $pids | wc -w) processes)"; }
for p in $(pgrep -f "[r]eal2sim_agent.serve .*$T/robosimstudio/examples/live/twins/"); do kill $p && echo "stopped page $p"; done
