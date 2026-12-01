#!/bin/bash
# Runs as the rss user. Every 5 min: delete NVRTC precompiled-header caches (~400 MB each) in the runner's OWN temp
# dir (TMPDIR=/home/rss/tmp) whose process has exited. Nothing outside /home/rss/tmp is touched.
T=/home/rss/tmp
while true; do
  for d in $T/__nvrtc_auto_pch_*_0; do
    [ -d "$d" ] || continue
    p=${d#$T/__nvrtc_auto_pch_}; p=${p%_0}
    [ -n "$p" ] && [ ! -d /proc/$p ] && rm -rf -- "$d" && echo "$(date +%T) removed $d"
  done
  sleep 300
done
