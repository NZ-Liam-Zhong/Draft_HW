#!/bin/bash
# Every 5 min: delete NVRTC precompiled-header caches /tmp/__nvrtc_auto_pch_<pid>_0 (~400 MB each) whose process has
# exited (user approved, 2026-11-03). Only that exact name pattern, only a numeric pid that no longer exists; live
# ones and everything else in /tmp are left alone.
while true; do
  for d in /tmp/__nvrtc_auto_pch_*_0; do
    [ -d "$d" ] || continue
    p=${d#/tmp/__nvrtc_auto_pch_}; p=${p%_0}
    case "$p" in *[!0-9]*|"") continue;; esac
    [ -d /proc/$p ] || { rm -rf -- "$d" && echo "$(date +%T) removed $d"; }
  done
  sleep 300
done
