#!/bin/bash
real="$(dirname "$0")/python.real"
if [ -n "$DOAB_SLOT_HELD" ]; then exec "$real" "$@"; fi
# warm Isaac service (isaac_doab/warm_worker.py): a level1 / measure_start client only queues a job and waits, so it
# needs no slot while a warm worker (which holds one) is alive; it re-enters here for a slot if it must run cold.
if [ -z "$DOAB_NO_WARM" ]; then
  case "$*" in *isaac_doab*/level1.py*|*isaac_doab*/measure_start.py*)
    if [ -n "$(find ${DOAB_WARM_DIR:-/tmp/doab_warm}/workers -name '*.alive' -newermt '-20 seconds' 2>/dev/null | head -1)" ]; then
      DOAB_SLOT_HELD=1 DOAB_WARM_CLIENT=1 exec "$real" "$@"
    fi;;
  esac
fi
N=${DOAB_ISAAC_SLOTS:-4}; said=""
while true; do
  for i in $(seq 0 $((N-1))); do
    exec 9>/tmp/isaac_slot_$i
    if flock -n 9; then
      export DOAB_SLOT_HELD=1
      # pin this slot's run to its own 4 cores (slot 0: 0-3 ... slot 3: 12-15)
      exec taskset -c $((i*4))-$((i*4+3)) "$real" "$@"
    fi
  done
  [ -z "$said" ] && { echo "waiting for an Isaac slot ($N in use on this VM)" >&2; said=1; }
  sleep 2
done
