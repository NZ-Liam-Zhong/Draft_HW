#!/bin/bash
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
while true; do
  r=$($S/vm.sh l4g 'cd ~/rss/fixes/f1j; n=0; for s in $(cat z_list.txt); do [ -f cmp2/$s/done ] && n=$((n+1)); done; echo $n $(wc -l < z_list.txt) $(grep -c f1z_ ~/drift_inv/results.txt) $(grep -c Z140DONE ~/rss/fixes/f1z/z140_loose.out)' 2>/dev/null)
  set -- $r; [ -n "$1" ] && [ "$1" = "$2" ] && [ "$3" -ge 6 ] && [ "$4" = 1 ] && { echo ALL_DONE $r; exit 0; }
  sleep 300
done
