#!/bin/bash
# after_simreal.sh: once all two sim-vs-real builds (cabinet on D, packing on C) have started, release the jobs held for
# them and restart release_priority.sh (the 35 eval rebuilds next).
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
while true; do
  n=0
  for h in rss-d-u rss-c-u; do
    n=$((n + $(ssh -n -o BatchMode=yes $h 'ls -d ~/rss/results/simreal__cabinet_ego__* ~/rss/results/simreal__pack_objects_ego__* 2>/dev/null | wc -l' 2>/dev/null | grep -v setlocale | tail -1)))
  done
  echo "$(date +%T) sim-vs-real builds started: $n of 2"
  [ "$n" -ge 2 ] && break
  sleep 60
done
for h in rss-d-u rss-c-u; do
  ssh -n -o BatchMode=yes $h 'cd ~/rss; r=0; while read s; do [ -f sources/$s/job.json.hold ] && [ ! -f sources/$s/job.json ] && mv sources/$s/job.json.hold sources/$s/job.json && r=$((r+1)); done < /home/rss/tmp/held_for_simreal.txt; echo "released $r"' 2>/dev/null | grep -v setlocale | sed "s/^/$h /"
done
# restart each host's feeder exactly as it was (saved in /home/rss/tmp/feeder_saved_1109.txt when it was paused)
for h in rss-d-u rss-c-u; do
  ssh -n -o BatchMode=yes $h 'f=/home/rss/tmp/feeder_saved_1109.txt; [ -f $f ] || exit; d=$(sed -n "s/^cd //p" $f); o=$(sed -n "s/^out=//p" $f); c=$(sed -n "s/^cmd=//p" $f); pgrep -f "[f]eeder.py --round" >/dev/null || { cd $d && setsid nohup $c >> $o 2>&1 < /dev/null & }; sleep 2; echo "feeder running: $(pgrep -fc "[f]eeder.py --round")"' 2>/dev/null | grep -v setlocale | sed "s/^/$h /"
done
setsid nohup bash $S/evalfix/release_priority.sh > /dev/null 2>&1 < /dev/null &
echo "$(date +%T) held jobs released; release_priority restarted"
