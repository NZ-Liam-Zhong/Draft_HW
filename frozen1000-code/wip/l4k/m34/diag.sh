#!/bin/bash
date -u; uptime
echo "== orch"; cat ~/rss/m34/orch2.pid; ps -o pid,etime,args -p $(cat ~/rss/m34/orch2.pid) | cut -c1-120
echo "== runner"; for p in $(pgrep -u $USER -f runner.py); do a=$(tr '\0' ' ' < /proc/$p/cmdline); case "$a" in *runner.py\ --queue*) ps -o pid,etime -p $p --no-headers; echo "  $a" | cut -c1-120;; esac; done
echo "== claude procs (pid etime cwd)"; for p in $(pgrep -u $USER -x claude) $(pgrep -u $USER -f "claude-cli/bin/claude"); do echo "$p $(ps -o etime= -p $p) $(readlink /proc/$p/cwd)"; done | sort -u
echo "== dq/fix/mated"; for p in $(pgrep -u $USER python); do a=$(tr '\0' ' ' < /proc/$p/cmdline); case "$a" in *dq.py*|*m34_fix.py*|*mated_check.py*|*level1.py*) echo "$p $(ps -o etime= -p $p) $a" | cut -c1-170;; esac; done
echo "== pages"; for p in $(pgrep -u $USER python); do a=$(tr '\0' ' ' < /proc/$p/cmdline); case "$a" in *real2sim_agent*serve*|*robosimstudio_real2sim_agent*up*) echo "$p $(ps -o etime= -p $p) $(readlink /proc/$p/cwd)" | cut -c1-160;; esac; done
echo "== orch.log tail"; tail -15 ~/rss/m34/orch.log; echo "== orch2.out"; tail -5 ~/rss/m34/orch2.out
echo "== runner.out tail"; tail -8 ~/rss/m34/runner.out; cat ~/rss/m34/cost.json
