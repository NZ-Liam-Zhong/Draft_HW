#!/bin/bash
# exits when every scene of s_h + s_g + v74b66 has a done marker on l4h or l4g
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
while true; do
  d=$( { $S/vm.sh l4h 'cd ~/rss/fixes/f1j/cmp && ls -d */done' ; $S/vm.sh l4g 'cd ~/rss/fixes/f1j/cmp && ls -d */done'; } 2>/dev/null | sed 's#/done##' | sort -u)
  want=$( { $S/vm.sh l4h 'cat ~/rss/fixes/f1j/s_h.txt'; $S/vm.sh l4g 'cat ~/rss/fixes/f1j/s_g.txt'; echo egoinfinity__Video_74b66f021ad0; } | grep . | sort -u)
  miss=$(comm -23 <(echo "$want") <(echo "$d") | wc -l)
  [ "$miss" = 0 ] && { echo ALL_DONE; exit 0; }
  sleep 120
done
