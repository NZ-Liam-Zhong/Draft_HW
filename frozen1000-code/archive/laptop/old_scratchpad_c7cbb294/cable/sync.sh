#!/bin/bash
# push the work copy (edited library + exporter) and tests to E's private dev lib
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/cable
tar cf - -C $S/work robosimstudio robosimstudio_materials rss_isaac_export -C $S tests | ssh rss-e 'D=/home/rss/rss/dev/cable; mkdir -p $D/stage && cd $D/stage && tar xf - && cp -r robosimstudio robosimstudio_materials rss_isaac_export $D/lib/ && rm -rf $D/tests && cp -r tests $D/ && cd $D && rm -rf stage && chown -R rss:rss $D' 2>&1 | grep -v setlocale
true
