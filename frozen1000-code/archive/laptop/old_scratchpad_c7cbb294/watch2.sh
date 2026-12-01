#!/bin/bash
# Watch everything in the RSS batch every 5 min; exit with one ALERT line on the first problem so Claude is notified.
#   laptop: API proxy + reverse tunnels, dispatcher, delivery pull, rod promotion loop
#   D: runner/feeder alive, slots busy, new runner errors, agents restarting (API trouble), tunnel reaches the API,
#      GPU memory, local disk, stage-1 test runners, publishing stalled
#   C: re-export lanes, Isaac failures; shared disk file slots
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; LOG=$S/watch.log; NAS=/mnt/nas/Finished_Scenes/rss
alert() { echo "$(date +%T) ALERT: $*" | tee -a $LOG; exit 1; }
dq() { ssh -n -o BatchMode=yes -o ConnectTimeout=20 rss-d-u "$@" 2>/dev/null | grep -v setlocale; }
isaac_fail() { grep -E ": FAIL \[[A-Za-z]+, [A-Za-z]+, False" $S/rods_reexport.log 2>/dev/null | wc -l; }
base_err=$(dq 'grep -c "runner error" ~/rss/runner/logs/runner.log' | tail -1)
base_restart=$(dq 'grep -c "without delivering; restarting" ~/rss/runner/logs/runner.log' | tail -1)
base_s1err=$(dq 'grep -cE "runner error|did not come up" /home/rss/s1/root/runner/logs/runner.log' | tail -1)
base_ifail=$(isaac_fail)
DQ='
    a=$(pgrep -fc "[c]odex exec"); x=$(pgrep -fc "[r]ss_isaac_export|[i]saac_check.py|[g]rain_check.py"); pg=$(pgrep -fc "[s]erve --port 81.. --scene /home/rss/rss/")
    e=$(grep -c "runner error" ~/rss/runner/logs/runner.log); rs=$(grep -c "without delivering; restarting" ~/rss/runner/logs/runner.log)
    r=0; cd ~/rss/sources; for s in $(ls -d */job.json | cut -d/ -f1); do ls -d ~/rss/results/${s}__* >/dev/null 2>&1 || r=$((r+1)); done
    i=$(df -i /autodl-fs/data | tail -1 | awk "{print \$4}"); h=$(df -m /home | tail -1 | awk "{print \$4}")
    run=$(pgrep -fc "[r]unner.py --gpus 0,1,2 --per-gpu [0-9]"); fd=$(pgrep -fc "[f]eeder.py")
    t1=$(pgrep -fc "[r]unner.py --queue /home/rss/s1"); t2=$(pgrep -fc "[r]unner.py --retrofit /home/rss/s1")
    s1e=$(grep -cE "runner error|did not come up" /home/rss/s1/root/runner/logs/runner.log 2>/dev/null)
    s1n=$(ls /home/rss/s1/root/results/*/status.json 2>/dev/null | wc -l)
    api=$(curl -s -o /dev/null -m 20 -x http://127.0.0.1:18888 -w "%{http_code}" https://api.openai.com/v1/models)
    g=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | sort -n | tail -1)
    echo "$a $x $e $rs $r $i $h $run $fd $t1 $t2 $s1e $s1n $api $g $pg"'
nas_last=$(ls $NAS | grep -vc '^_'); nas_t=$(date +%s); low_d=0
while true; do
  # --- laptop
  pgrep -f "[c]onnect_proxy.py 18888" >/dev/null || alert "laptop API proxy (connect_proxy.py) is down"
  pgrep -f "[t]unnels.sh" >/dev/null || alert "laptop reverse-tunnel keeper (tunnels.sh) is down"
  pgrep -f "[d]ispatch.py --queue" >/dev/null || alert "dispatcher is down"
  pgrep -f "[p]ull_results.py --host rss-d-u" >/dev/null || alert "D delivery pull (pull_results.py) is down"
  claims=$(ls $S/rods_claims 2>/dev/null | wc -l)
  [ "$claims" -lt 118 ] && ! pgrep -f "[p]romote_rods.sh loop" >/dev/null && alert "rod promotion loop is down"
  # --- D
  d=$(dq "$DQ" | tail -1)
  [ -z "$d" ] && { sleep 30; d=$(dq "$DQ" | tail -1); }   # one ssh hiccup is not an outage: retry before alerting
  [ -z "$d" ] && { sleep 60; d=$(dq "$DQ" | tail -1); }
  [ -z "$d" ] && alert "D unreachable over ssh (3 tries)"
  read a x e rs r i h run fd t1 t2 s1e s1n api g pg <<< "$d"
  [ "$run" -ge 1 ] || alert "D batch runner is not running"
  [ "$fd" -ge 1 ] || alert "D feeder is not running"
  [ "$i" -lt 15000 ] && alert "shared disk file slots low: $i free"
  [ "$h" -lt 3000 ] && alert "D local disk low: $h MB free"
  [ "$g" -gt 30500 ] && alert "D GPU memory near full: $g MiB on the fullest GPU"
  [ "$api" = 000 ] && alert "D cannot reach the OpenAI API through the tunnel (agents will fail)"
  [ "$e" -gt "$base_err" ] && alert "D new runner errors ($base_err -> $e): $(dq 'grep "runner error" ~/rss/runner/logs/runner.log | tail -2')"
  [ "$rs" -ge $((base_restart + 3)) ] && alert "D agents restarting without delivering ($base_restart -> $rs): API or network trouble?"
  [ "$s1e" -gt "${base_s1err:-0}" ] && alert "stage-1 test runner error: $(dq 'grep -E "runner error|did not come up" /home/rss/s1/root/runner/logs/runner.log | tail -2')"
  [ "$s1n" -lt 6 ] && [ $((t1 + t2)) -lt 1 ] && alert "stage-1 test runners stopped with $s1n/6 finished"
  [ "$s1n" -ge 6 ] && [ ! -e $S/s1/.done_alerted ] && { touch $S/s1/.done_alerted; alert "stage-1 tests finished (6/6): review them"; }
  # a batch slot is busy while its page is up (agent, final check) or it exports; test agents are not batch slots
  busy=$((pg + x)); if [ "$busy" -lt 12 ]; then low_d=$((low_d+1)); else low_d=0; fi
  [ "$low_d" -ge 3 ] && alert "D under-used for 15 min: $pg batch pages, $x exports, $r clips ready"
  nas=$(ls $NAS | grep -vc '^_')
  if [ "$nas" -gt "$nas_last" ]; then nas_last=$nas; nas_t=$(date +%s); fi
  [ $(( $(date +%s) - nas_t )) -gt 5400 ] && alert "no new scene on the NAS for 90 min (still $nas)"
  # --- C
  c=$(ssh -n -o BatchMode=yes -o ConnectTimeout=20 rss-c 'pgrep -fc "[r]un.sh"' 2>/dev/null | tail -1)
  # lanes sit between scenes (push/pull) for a minute on small scenes: two low readings in a row before alerting
  if [ "$claims" -lt 118 ] && [ "${c:-0}" -lt 5 ]; then low_c=$((${low_c:-0}+1)); else low_c=0; fi
  [ "${low_c:-0}" -ge 2 ] && alert "C re-export lanes down: ${c:-?} running on C for 10 min, $claims/118 claimed"
  f=$(isaac_fail); p=$(grep -c ": PASS" $S/rods_reexport.log 2>/dev/null)
  [ "$f" -ge $((base_ifail + 3)) ] && alert "C re-export: $f Isaac failures (was $base_ifail) vs $p full passes -- review"
  echo "$(date +%T) D: $pg batch pages, $a agents, $x exports, $r ready, files free $i, api $api, gpu max ${g}MiB | test $s1n/6 | NAS $nas | C: ${c:-?} lanes, $claims/118, $p pass, $(grep -c ': FAIL' $S/rods_reexport.log) fail ($f Isaac)" >> $LOG
  sleep 300
done
