#!/bin/bash
# Cap concurrent Isaac processes on this VM: ~/rss/isaac/bin/python becomes a wrapper that takes one of N slot locks
# (/tmp/isaac_slot_0..N-1, N = DOAB_ISAAC_SLOTS or 3) for the life of the process, waiting while all are taken.
set -e
B=$HOME/rss/isaac/bin
if [ ! -e $B/python.real ]; then mv $B/python $B/python.real; fi
cat > $B/python.new <<'W'
#!/bin/bash
real="$(dirname "$0")/python.real"
if [ -n "$DOAB_SLOT_HELD" ]; then exec "$real" "$@"; fi
N=${DOAB_ISAAC_SLOTS:-8}; said=""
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
W
chmod +x $B/python.new && mv $B/python.new $B/python
$B/python -c "import sys; print('wrapper ok', sys.version.split()[0])"
