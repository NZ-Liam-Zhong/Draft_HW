#!/bin/bash
# restart the watcher once the D drain-restart finished (the watcher alerts on "feeder not running" during the drain)
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
until grep -q '^.* done: ' $S/drainD/drain.log; do sleep 60; done
sleep 60; cd $S && pgrep -f '[w]atch5.sh' >/dev/null || (setsid nohup bash watch5.sh >> watch5.restart.out 2>&1 < /dev/null &)
echo "$(date -u +%FT%TZ) watcher restarted after D restart" >> $S/drainD/drain.log
