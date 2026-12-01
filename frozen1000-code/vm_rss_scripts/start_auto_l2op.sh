#!/bin/bash
if pgrep -f "bash /home/test/rss/auto_l2op.sh" >/dev/null; then echo "$(hostname) already"; else mkdir -p ~/rss/auto_l2op; setsid nohup bash /home/test/rss/auto_l2op.sh > /home/test/rss/auto_l2op/loop.log 2>&1 < /dev/null & sleep 1; echo "$(hostname) loop started"; fi
