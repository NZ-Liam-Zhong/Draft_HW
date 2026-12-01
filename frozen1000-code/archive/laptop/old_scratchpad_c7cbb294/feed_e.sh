#!/bin/bash
# Laptop loop that keeps machine E's Claude runners fed with eval rebuild clips (see feed_e/feed_e.py docstring).
# Stop: touch /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/feed_e/STOP
cd /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/feed_e
exec python3 -u feed_e.py --every 180
