#!/bin/bash
# pause the fix queue: the runner processes, then every process working inside a fix twin (agents, pages, exports)
for p in $(pgrep -f "runner.py --retry-failed|runner.py --retrofit"); do [ "$p" != "$$" ] && kill $p 2>/dev/null; done
sleep 3
n=0
for p in $(pgrep -u "$USER" -f "python|node|claude|gemini"); do
  [ "$p" = "$$" ] && continue
  c=$(readlink /proc/$p/cwd 2>/dev/null); a=$(tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null)
  case "$c$a" in *twins/*__claude*|*twins/*__gemini*|*sources/*/twin*|*rss_isaac_export*) kill $p 2>/dev/null && n=$((n+1));; esac
done
sleep 5; echo "stopped $n; runner left: $(pgrep -fc 'runner.py --re')"
