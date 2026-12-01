#!/bin/bash
# push local tests (and later the work lib) to E's dev copy
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/cable
tar cf - -C $S tests | ssh rss-e 'D=/home/rss/rss/dev/cable; tar xf - -C $D && chown -R rss:rss $D/tests' 2>&1 | grep -v setlocale
true
