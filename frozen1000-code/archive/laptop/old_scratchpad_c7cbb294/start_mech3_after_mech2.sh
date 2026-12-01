#!/bin/bash
# Queue (user, 2026-11-06): start the targeted retrofit lane mech3 once mech2 (soft-part snaps, 10 scenes) has finished all.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
until [ "$(ssh -n -o BatchMode=yes rss-c-u 'ls -d /home/rss/mech2/results/*/status.json 2>/dev/null | wc -l' 2>/dev/null | grep -v setlocale | tail -1)" -ge 10 ] 2>/dev/null; do sleep 300; done
ssh -n -o BatchMode=yes rss-c-u 'for p in $(pgrep -f "[r]unner.py --retrofit /home/rss/mech2/"); do kill $p; done; bash /home/rss/mech3/start.sh' 2>&1 | grep -v setlocale
cd $S && setsid nohup bash ./push_mech3.sh $S/mech3_list.csv 3 > push_mech3.out 2>&1 < /dev/null &
cd $S && setsid nohup bash ./pull_retrofits_mech3.sh rss-c /home/rss/mech3 loop > pull_mech3.out 2>&1 < /dev/null &
echo "$(date +%T) mech3 started after mech2 finished"
