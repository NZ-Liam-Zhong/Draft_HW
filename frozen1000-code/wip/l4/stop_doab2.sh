#!/bin/bash
# kill agent CLI processes whose working folder is a doability twin (their command line does not name it)
n=0
for p in $(pgrep -f "claude-cli|bin/claude|node"); do
  c=$(readlink /proc/$p/cwd 2>/dev/null)
  case "$c" in *__doab*) kill $p 2>/dev/null && n=$((n+1));; esac
done
sleep 3; echo "killed $n; agent processes in doab twins left: $(for p in $(pgrep -f "claude-cli|bin/claude|node"); do readlink /proc/$p/cwd; done 2>/dev/null | grep -c __doab)"
