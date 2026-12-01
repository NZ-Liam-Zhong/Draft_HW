#!/bin/bash
# Overnight watcher (2026-11-04): Gemini retrofits on C (gem_screw, gem_hard), soft-object re-export, laptop loops.
# Every 5 min; exits with one ALERT line on the first problem so Claude is notified.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; LOG=$S/watch3.log
alert() { echo "$(date +%T) ALERT: $*" | tee -a $LOG; exit 1; }
cq() { ssh -n -o BatchMode=yes -o ConnectTimeout=20 rss-c "$@" 2>/dev/null | grep -v setlocale; }
APIERR='RESOURCE_EXHAUSTED|"code":429|Quota exceeded|quota exceeded|rate limit|Rate limit'
base_api=$(cq "grep -lE '$APIERR' /home/rss/gem_*/runner/logs/*/agent.jsonl 2>/dev/null | wc -l" | tail -1)
base_rs=$(cq "cat /home/rss/gem_*/runner/logs/runner.log 2>/dev/null | grep -c 'without delivering; restarting'" | tail -1)
while true; do
  pgrep -f "[c]onnect_proxy.py 18888" >/dev/null || alert "laptop API proxy is down"
  pgrep -f "[t]unnels.sh" >/dev/null || alert "laptop reverse-tunnel keeper is down"
  st=$(cq "a=\$(grep -lE '$APIERR' /home/rss/gem_*/runner/logs/*/agent.jsonl 2>/dev/null | wc -l); rs=\$(cat /home/rss/gem_*/runner/logs/runner.log 2>/dev/null | grep -c 'without delivering; restarting'); r1=\$(pgrep -u rss -fc '[r]unner.py --retrofit /home/rss/gem_screw'); r2=\$(pgrep -u rss -fc '[r]unner.py --retrofit /home/rss/${HARDROOT:-gem_hard}'); n1=\$(ls /home/rss/gem_screw/results/*/status.json 2>/dev/null | wc -l); n2=\$(ls /home/rss/${HARDROOT:-gem_hard}/results/*/status.json 2>/dev/null | wc -l); ag=\$(pgrep -u rss -fc '[g]emini -m'); st=\$(cat /home/rss/gem_*/runner/logs/runner.log 2>/dev/null | grep -c 'retrofit with'); echo \$a \$rs \$r1 \$r2 \$n1 \$n2 \$ag \$st" | tail -1)
  [ -z "$st" ] && { sleep 60; st=$(cq "echo retry" | tail -1); [ -z "$st" ] && alert "C unreachable"; continue; }
  read a rs r1 r2 n1 n2 ag started <<< "$st"
  [ "$started" = "$last_started" ] && idle=$((idle+1)) || idle=0; last_started=$started
  [ "$idle" -ge 8 ] && [ "$n1" -lt 127 ] && alert "no new retrofit started in 40 min ($n1/127 screws done): feeder stalled?"
  [ "$a" -gt "$base_api" ] && alert "Gemini API errors (quota/rate) in $((a-base_api)) new sessions"
  [ "$rs" -ge $((base_rs + 3)) ] && alert "Gemini agents exiting without delivering ($base_rs -> $rs): API trouble?"
  [ "$n1" -lt 127 ] && [ "$r1" -lt 1 ] && alert "screw retrofit runner stopped with $n1/127 done"
  pgrep -f "[p]ull_retrofits_gem.sh rss-c /home/rss/gem_screw" >/dev/null || alert "guarded delivery loop for screws is down"
  [ -n "$HARDN" ] && [ "$n2" -ge "$HARDN" ] && [ ! -e $S/.hard_alerted_$HARDN ] && { touch $S/.hard_alerted_$HARDN; alert "hard batch finished ($n2): review it"; }
  i=$(ssh -n -o BatchMode=yes rss-d 'df -i /autodl-fs/data | tail -1' 2>/dev/null | awk '{print $4}')
  [ -n "$i" ] && [ "$i" -lt 15000 ] && alert "shared disk file slots low: $i"
  soft="$(grep -c ': PASS' $S/soft_reexport.log)/$(grep -c ': FAIL' $S/soft_reexport.log)"
  del=$(grep -c DELIVERED $S/pull_retrofits_gem.log 2>/dev/null); rej=$(grep -c "content check" $S/pull_retrofits_gem.log 2>/dev/null)
  echo "$(date +%T) screws $n1/127 (runner $r1), hard $n2/${HARDN:-?}, gemini agents $ag | delivered $del, content-rejected $rej | soft pass/fail $soft | files free $i" >> $LOG
  sleep 300
done
