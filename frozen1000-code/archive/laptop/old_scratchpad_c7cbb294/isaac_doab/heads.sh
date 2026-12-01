#!/bin/bash
# heads.sh <scene>...: the first lines of each twin's DOABILITY_L1.md
W=~/rss/robosimstudio/examples/live/twins
for p in "$@"; do T=$(ls -d $W/${p}*__level1 2>/dev/null | head -1); [ -z "$T" ] && continue
  echo "=== $(basename $T)"; grep -v '^\s*$' $T/doability/DOABILITY_L1.md 2>/dev/null | head -9 | cut -c1-300; done
