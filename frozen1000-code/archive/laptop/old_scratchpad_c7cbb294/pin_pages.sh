#!/bin/bash
# pin_pages.sh (D, run as rss; 2026-11-06): pin each twin page to its own 8-CPU block (port 8100+i -> CPUs 8i..8i+7).
# The pages' Embree ray tracer sizes its thread pool from the CPUs a process may use (208 here) and ignores the
# OMP/MKL caps, so pages ran 11-24 cores each against D's 51-core quota (load 65-80). Pinned, 6 pages use <= 48.
# Pages already running keep full affinity (their Embree pool was sized for 208 CPUs; pinning it to 8 made the
# load jump 70 -> 108). Undo: kill this loop, then taskset -a -p -c 0-207 <pid> for each page.
while true; do
  for p in $(pgrep -u rss -f "[s]erve --port 81[0-9][0-9] "); do
    age=$(ps -o etimes= -p $p | tr -d " "); [ "${age:-999}" -gt 180 ] && continue  # only new pages: pinned before Embree sizes its pool
    port=$(ps -o args= -p $p | grep -oE "\-\-port 81[0-9][0-9]" | awk '{print $2}'); i=$(( (port - 8100) % 6 ))
    want="$((i*8))-$((i*8+7))"
    [ "$(taskset -c -p $p 2>/dev/null | awk -F': ' '{print $2}')" = "$want" ] || taskset -a -p -c $want $p > /dev/null 2>&1
  done
  sleep 30
done
