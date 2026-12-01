#!/bin/bash
# Move N held (not released, not started) egoinfinity clips from $1 to $2, 20 per tar stream.
SRC=$1; DST=$2; N=$3
ids=$(ssh -o BatchMode=yes $SRC "cd ~/rss/sources; for d in egoinfinity__*; do [ -e \$d/job.json.hold ] && [ ! -e \$d/job.json ] || continue; ls -d ~/rss/results/\${d}__* >/dev/null 2>&1 && continue; echo \$d; done | tail -n $N" 2>/dev/null)
set -- $ids; moved=0
while [ $# -gt 0 ]; do
  batch=""; for i in $(seq 1 20); do [ $# -gt 0 ] && { batch="$batch $1"; shift; }; done
  if ssh -o BatchMode=yes $SRC "cd ~/rss/sources && tar cf - $batch" 2>/dev/null | ssh -o BatchMode=yes -o ServerAliveInterval=15 $DST "cd ~/rss/sources && tar xf -" 2>/dev/null; then
    ok=$(ssh -o BatchMode=yes $DST "cd ~/rss/sources && for d in $batch; do [ -e \$d/job.json.hold ] && [ -e \$d/clip.mp4 ] && echo \$d; done" 2>/dev/null)
    ok=$(echo $ok); [ -n "$ok" ] && ssh -o BatchMode=yes $SRC "cd ~/rss/sources && rm -rf -- $ok" 2>/dev/null  # one line: a newline split the remote command
    moved=$((moved + $(echo $ok | wc -w)))
  fi
  echo "$(date +%T) moved so far $moved"
done
echo "DONE moved $moved"
