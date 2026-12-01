#!/bin/bash
# Stop the batch on this host: watchers, feeder, runners (queue + retry) with every process under them, pages,
# reaper. Restore status.json for scenes the retry runner had taken (status.prev.json alone).
R=~/rss; log() { echo "$(hostname) $*"; }
pkill -f "[r]estart_when_stuck.sh"; pkill -f "[o]verlap_queue.sh"; pkill -f "[r]estart_retry.sh"; pkill -f "[f]eeder.py --round"
tree() { for c in $(pgrep -P $1); do tree $c; done; echo $1; }
pids=""; for q in $(pgrep -f "[r]unner.py --gpus"); do pids="$pids $(tree $q)"; done
kill -TERM $pids 2>/dev/null; sleep 10; kill -KILL $pids 2>/dev/null; sleep 2
pkill -9 -f "[r]eal2sim_agent.serve"; pkill -f "[r]eap_pages.sh"; sleep 2
# stop any stray dev runs under ~/rss/dev (the rod agent's)
for p in $(pgrep -f "[r]ss/dev/"); do kill -9 $p 2>/dev/null; done
r=0; for d in $R/results/*/; do [ -f $d/status.prev.json ] && [ ! -f $d/status.json ] && { mv $d/status.prev.json $d/status.json; r=$((r+1)); }; done
ip=0; for d in $R/results/*/; do [ -f $d/status.json ] || ip=$((ip+1)); done
log "stopped $(echo $pids | wc -w) runner processes | restored $r retry status files | left unfinished: $ip | runners $(pgrep -fc '[r]unner.py') pages $(pgrep -fc '[r]eal2sim_agent.serve') codex $(pgrep -fc '[c]odex exec')"
