#!/bin/bash
# list level2.py children (python.real) whose parent is not a run_gap.py, for the level2gap root
for p in $(pgrep -f "python.real .*isaac_doab/level2/level2.py"); do
  pp=$(ps -o ppid= -p $p | tr -d " "); pa=$(ps -o args= -p $pp 2>/dev/null)
  tw=$(ps -o args= -p $p | grep -o "twins/[^ ]*__level2gap_g[0-9]*" | head -1)
  case "$pa" in *run_gap.py*) ;; *) echo "ORPHAN $p ppid=$pp parent=[${pa:0:60}] $tw"; [ "$1" = kill ] && kill $p;; esac
done
