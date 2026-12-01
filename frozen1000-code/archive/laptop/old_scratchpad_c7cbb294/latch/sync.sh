#!/bin/bash
# push the work copy (edited library + exporter) and tests to the private dev copy on E's local disk
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/latch
tar cf - -C $S/work robosimstudio rss_isaac_export -C $S tests | ssh rss-e 'D=/home/rss/rss/dev/latch; mkdir -p $D/stage $D/lib && cd $D/stage && tar xf - && cp -r robosimstudio rss_isaac_export $D/lib/ && cp -r tests $D/ && cd $D && rm -rf stage && chown -R rss:rss $D' 2>&1 | grep -v setlocale
