#!/bin/bash
# As the rss user on container D: stop the runner with every process under it, its pages (of scenes not finished),
# the feeder and the page reaper; then start everything again from start_d.sh.
R=~/rss; log() { echo "$(date -u +%FT%TZ) $*"; }
pkill -f "[f]eeder.py --round"; pkill -f "[r]eap_pages.sh loop"
tree() { for c in $(pgrep -P $1); do tree $c; done; echo $1; }
pids=""; for q in $(pgrep -f "[r]unner.py --gpus"); do pids="$pids $(tree $q)"; done
log "stopping runner and $(echo $pids | wc -w) processes"
kill -TERM $pids 2>/dev/null; sleep 12; kill -KILL $pids 2>/dev/null; sleep 2
for p in $(pgrep -f "real2sim_agent.serve"); do
  n=$(tr "\0" " " < /proc/$p/cmdline 2>/dev/null | grep -o "\-\-scene \S*" | sed "s#.*/twins/##; s#/.*##")
  [ -n "$n" ] && [ ! -f $R/results/$n/status.json ] && kill -9 $p && log "stopped page $p ($n)"
done
pgrep -f "[r]unner.py --gpus" && { log "runner survived; aborting"; exit 1; }
sed -i "s/--per-gpu [0-9]* --agents codex/--per-gpu $1 --agents codex/; s/(3 GPUs x [0-9]*)/(3 GPUs x $1)/" $R/runner/start_d.sh
bash $R/runner/start_d.sh
