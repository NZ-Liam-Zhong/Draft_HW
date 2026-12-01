#!/bin/bash
# push working copies of edited files + tests to the C dev copy
cd /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/mechlib
tar cf - -C work robosimstudio rss_isaac_export -C .. tests | ssh rss-c 'D=/autodl-fs/data/rss/hosts/C/dev/mechlib; mkdir -p $D/stage && cd $D/stage && tar xf - && cp -r robosimstudio rss_isaac_export tests .. && cd .. && rm -rf stage && chown -R rss:rss $D' 2>&1 | grep -v setlocale
