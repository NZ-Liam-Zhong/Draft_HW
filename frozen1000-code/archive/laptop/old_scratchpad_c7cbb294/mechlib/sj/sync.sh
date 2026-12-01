#!/bin/bash
# push edited files + tests to the C dev copy (as rss)
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/mechlib/sj
cd $S
tar cf - -C work/robosimstudio robosimstudio/specs/mechanism.py robosimstudio/core/mechanisms.py robosimstudio/scene/mechanisms.py \
  -C $S/work/rss_real2sim_pipeline rss_isaac_export/usd_export.py rss_isaac_export/isaac_check.py \
  -C $S tests | ssh rss-c-u 'D=/autodl-fs/data/rss/hosts/C/dev/mechlib; cd $D && tar xf - --no-same-owner' 2>&1 | grep -v setlocale
