#!/bin/bash
# stop_fleets.sh: stop the claim loops (fr_fleet.sh) on this VM; running scenes finish. Exact PIDs via ps, never pkill -f.
for p in $(ps -eo pid,args | awk '$2=="bash" && $3=="tools/fr_fleet.sh"{print $1}'); do
  # only the loop parent (ppid 1), not its per-scene subshells
  [ "$(ps -o ppid= -p $p | tr -d ' ')" = 1 ] && kill $p && echo "stopped $p"
done
