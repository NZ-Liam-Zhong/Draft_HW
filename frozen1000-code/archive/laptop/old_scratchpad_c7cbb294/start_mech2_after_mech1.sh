#!/bin/bash
# Queue (user, 2026-11-06): start the soft-part retrofit lane mech2 once mech1 (new-mechanism retrofits) has finished.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
until [ "$(ssh -n -o BatchMode=yes rss-c-u 'n=$(ls -d /home/rss/mech1/results/*/status.json 2>/dev/null | wc -l); r=$(pgrep -f "[r]unner.py --retrofit /home/rss/mech1/" | wc -l); [ $n -ge 20 ] || [ $r = 0 ] && echo go' 2>/dev/null | grep -v setlocale | tail -1)" = go ]; do sleep 300; done
ssh -n -o BatchMode=yes rss-c-u 'for p in $(pgrep -f "[r]unner.py --retrofit /home/rss/mech1/"); do kill $p; done' 2>/dev/null
ssh -n -o BatchMode=yes rss-c-u 'bash /home/rss/mech2/start.sh' 2>&1 | grep -v setlocale
cd $S && setsid nohup bash ./push_mech2.sh $S/mech2_list.csv 3 > push_mech2.out 2>&1 < /dev/null &
cd $S && setsid nohup bash ./pull_retrofits_mech2.sh rss-c /home/rss/mech2 loop > pull_mech2.out 2>&1 < /dev/null &
echo "$(date +%T) mech2 started after mech1 finished"
