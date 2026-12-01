#!/bin/bash
# stop Isaac runs that started before the slot limiter (argv[0] is bin/python, not bin/python.real) and are > 5 min old
n=0
for p in $(pgrep -f "^/home/test/rss/isaac/bin/python "); do
  a=$(tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null)
  case "$a" in /home/test/rss/isaac/bin/python.real*) continue;; esac
  et=$(ps -o etimes= -p $p | tr -d ' ')
  [ -n "$et" ] && [ "$et" -gt 300 ] && kill $p && n=$((n+1))
done
sleep 5; echo "$(hostname): stopped $n old Isaac runs; load $(cut -d' ' -f1 /proc/loadavg); isaac now $(pgrep -fc 'isaac/bin/python')"
