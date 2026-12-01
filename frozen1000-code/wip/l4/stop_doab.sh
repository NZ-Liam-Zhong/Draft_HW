#!/bin/bash
# stop the doability queue, its drivers, agent sessions and pages (match by full command line, never this script)
for p in $(pgrep -f "rss/dqq.py|rss/dq.py|__doab"); do [ "$p" != "$$" ] && kill $p 2>/dev/null; done
sleep 5
for p in $(pgrep -f "__doab"); do [ "$p" != "$$" ] && kill -9 $p 2>/dev/null; done
echo "left: $(pgrep -fc '__doab|rss/dq')"
