#!/bin/bash
# stop doability queues, drivers, and every process working inside a doability twin (agents, pages)
for p in $(pgrep -f "rss/dqq.py|rss/dq.py|dqq.py q_|dqq.py pilot"); do [ "$p" != "$$" ] && kill $p 2>/dev/null; done
sleep 3
for p in $(pgrep -u "$USER" -f "python|node|claude|gemini"); do
  [ "$p" = "$$" ] && continue
  c=$(readlink /proc/$p/cwd 2>/dev/null); a=$(tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null)
  case "$c$a" in *__doab*) kill $p 2>/dev/null;; esac
done
sleep 5
left=0; for p in $(pgrep -u "$USER" -f "python|node|claude|gemini"); do c=$(readlink /proc/$p/cwd 2>/dev/null); a=$(tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null); case "$c$a" in *__doab*|*dqq.py*) left=$((left+1));; esac; done
echo "left $left; gpu $(nvidia-smi --query-gpu=memory.used --format=csv,noheader)"
