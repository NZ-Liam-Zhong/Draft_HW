#!/bin/bash
# Watch D (batch) and C (rod re-export) every 5 min; exit with an ALERT line on the first problem so Claude is
# notified at once. Healthy ticks go to watch.log.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; LOG=$S/watch.log
low_d=0; last_err=$(ssh -n -o BatchMode=yes rss-d-u 'grep -c "runner error" ~/rss/runner/logs/runner.log' 2>/dev/null | tail -1)
# an Isaac failure (3rd gate) is a real failure; roundtrip-only failures of rod scenes are a known MuJoCo-replay limit
isaac_fail() { grep -E ": FAIL \[[A-Za-z]+, [A-Za-z]+, False" $S/rods_reexport.log 2>/dev/null | wc -l; }
fail_streak_seen=$(isaac_fail)
alert() { echo "$(date +%T) ALERT: $*" | tee -a $LOG; exit 1; }
while true; do
  d=$(ssh -n -o BatchMode=yes -o ConnectTimeout=20 rss-d-u '
    a=$(pgrep -fc "[c]odex exec"); x=$(pgrep -fc "[r]ss_isaac_export|[i]saac_check.py|[g]rain_check.py")
    e=$(grep -c "runner error" ~/rss/runner/logs/runner.log)
    r=0; cd ~/rss/sources; for s in $(ls -d */job.json | cut -d/ -f1); do ls -d ~/rss/results/${s}__* >/dev/null 2>&1 || r=$((r+1)); done
    last=$(grep "with codex on" ~/rss/runner/logs/runner.log | tail -1 | cut -c1-19)
    i=$(df -i /autodl-fs/data | tail -1 | awk "{print \$4}")
    run=$(pgrep -fc "[r]unner.py --gpus"); fd=$(pgrep -fc "[f]eeder.py")
    echo "$a $x $e $r $i $run $fd $last"' 2>/dev/null | grep -v setlocale | tail -1)
  [ -z "$d" ] && alert "D unreachable"
  read a x e r i run fd last <<< "$d"
  [ "$run" -ge 1 ] || alert "D runner not running"
  [ "$fd" -ge 1 ] || alert "D feeder not running"
  [ "$i" -lt 15000 ] && alert "shared disk file slots low: $i free"
  [ "$e" -gt "$last_err" ] && alert "D new runner errors ($last_err -> $e): $(ssh -n -o BatchMode=yes rss-d-u 'grep "runner error" ~/rss/runner/logs/runner.log | tail -2' 2>/dev/null | grep -v setlocale)"
  busy=$((a + x))
  if [ "$busy" -lt 12 ]; then low_d=$((low_d+1)); else low_d=0; fi
  [ "$low_d" -ge 3 ] && alert "D under-used for 15 min: $a agents, $x exports, $r clips ready, last start $last"
  nas=$(ls /mnt/nas/Finished_Scenes/rss | grep -vc '^_')
  c=$(ssh -n -o BatchMode=yes -o ConnectTimeout=20 rss-c 'pgrep -fc "[r]un.sh"' 2>/dev/null | tail -1)
  lanes=$(pgrep -fc "[r]ods_reexport.sh")
  claims=$(ls $S/rods_claims 2>/dev/null | wc -l)
  [ "$claims" -lt 118 ] && [ "${c:-0}" -lt 6 ] && alert "C re-export lanes down: ${c:-?} running on C, $lanes local, $claims/118 claimed"
  fails=$(isaac_fail); passes=$(grep -c ": PASS" $S/rods_reexport.log 2>/dev/null)
  [ "$fails" -ge $((fail_streak_seen + 3)) ] && alert "C re-export: $fails Isaac failures vs $passes PASS -- review"
  echo "$(date +%T) D: $a agents, $x exports, $r ready, disk free $i | NAS $nas | C: ${c:-?} lanes, $claims/118 claimed, $passes pass, $(grep -c ": FAIL" $S/rods_reexport.log) fail ($fails in Isaac)" >> $LOG
  sleep 300
done
