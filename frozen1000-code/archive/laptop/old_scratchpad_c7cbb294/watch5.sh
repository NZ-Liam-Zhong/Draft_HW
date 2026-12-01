#!/bin/bash
# Watcher (2026-11-05): Gemini retrofits on C (gem_screw 110, gem_hard68 43) and D (gem_d 42). Every 5 min; exits with
# one ALERT line on the first problem.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; LOG=$S/watch3.log
alert() { echo "$(date +%T) ALERT: $*" | tee -a $LOG; exit 1; }
APIERR='RESOURCE_EXHAUSTED|"code":429|Quota exceeded|quota exceeded'
# per host: "<root>:<total> ..." -> prints per root: done runner_alive started ; then api_err_files restarts agents
probe() {  # $1 host, rest roots as name:total
  local h=$1; shift; local q=""
  for rt in "$@"; do r=${rt%%:*}; q="$q echo \$(ls /home/rss/$r/results/*/status.json 2>/dev/null | wc -l) \$(pgrep -u rss -fc '[r]unner.py --retrofit /home/rss/$r/') \$(grep -c 'retrofit with' /home/rss/$r/runner/logs/runner.log 2>/dev/null);"; done
  q="$q echo \$(grep -lE '$APIERR' /home/rss/gem_*/runner/logs/*/agent.jsonl 2>/dev/null | wc -l) \$(cat /home/rss/gem_*/runner/logs/runner.log 2>/dev/null | grep -c 'without delivering; restarting') \$(pgrep -u rss -fc '[g]emini -m')"
  ssh -n -o BatchMode=yes -o ConnectTimeout=20 $h "$q" 2>/dev/null | grep -v setlocale
}
declare -A base_api base_rs last idle
C_ROOTS=""; D_ROOTS=""
for h in rss-c rss-d; do t=$(probe $h $([ $h = rss-c ] && echo $C_ROOTS || echo $D_ROOTS) | tail -1); base_api[$h]=$(echo $t | cut -d' ' -f1); base_rs[$h]=$(echo $t | cut -d' ' -f2); done
while true; do
  pgrep -f "[c]onnect_proxy.py 18888" >/dev/null || alert "laptop API proxy is down"
  pgrep -f "[t]unnels.sh" >/dev/null || alert "laptop reverse-tunnel keeper is down"
  line="$(date +%T)"
  for h in rss-c rss-d; do
    [ $h = rss-d ] && [ -z "$D_ROOTS" ] && continue
    roots=$([ $h = rss-c ] && echo $C_ROOTS || echo $D_ROOTS)
    out=$(probe $h $roots); [ -z "$out" ] && { sleep 60; out=$(probe $h $roots); [ -z "$out" ] && alert "$h unreachable"; }
    i=0; for rt in $roots; do i=$((i+1)); r=${rt%%:*}; tot=${rt##*:}
      read n alive st <<< "$(echo "$out" | sed -n ${i}p)"
      [ "$n" -lt "$tot" ] && [ "$alive" -lt 1 ] && alert "$h $r runner stopped with $n/$tot done"
      [ "$st" = "${last[$r]}" ] && idle[$r]=$((${idle[$r]:-0}+1)) || idle[$r]=0; last[$r]=$st
      [ "${idle[$r]}" -ge 16 ] && [ "$st" -lt "$tot" ] && alert "$h $r: no new retrofit started in 80 min ($st/$tot started): feeder stalled?"
      [ "$n" -ge "$tot" ] && [ ! -e $S/.done_$r ] && { touch $S/.done_$r; alert "$h $r finished ($n/$tot)"; }
      line="$line | $r $n/$tot"
      pgrep -f "[p]ull_retrofits_[a-zA-Z0-9]*.sh $h /home/rss/$r loop" >/dev/null || alert "delivery loop for $r is down"
    done
    read a rs ag <<< "$(echo "$out" | tail -1)"
    [ "$a" -gt "${base_api[$h]}" ] && alert "$h: Gemini quota/rate errors in $((a-${base_api[$h]})) new sessions"
    [ "$rs" -ge $((${base_rs[$h]} + 3)) ] && alert "$h: agents exiting without delivering (${base_rs[$h]} -> $rs)"
    line="$line ($h agents $ag)"
  done
  # D production creation (Codex on Azure, 2026-11-05)
  pd=$(ssh -n -o BatchMode=yes -o ConnectTimeout=20 rss-d "echo \$(pgrep -fc '[r]unner.py --gpus') \$(pgrep -fc '[f]eeder.py --round') \$(grep -lE '\"status\":(401|403|429)|rate limit|Rate limit|quota|Unauthorized|exceeded retry' /home/rss/rss/runner/logs/*/agent.jsonl 2>/dev/null | wc -l) \$(grep 'without delivering; restarting' /home/rss/rss/runner/logs/runner.log 2>/dev/null | grep -vc -f /home/rss/tmp/blocked_clips.txt) \$(ls /home/rss/rss/results/*/status.json 2>/dev/null | wc -l)" 2>/dev/null | grep -v setlocale | tail -1)
  read prun pfeed perr prs pres <<< "$pd"
  [ -z "${base_perr+x}" ] && { base_perr=$perr; base_prs=$prs; }
  [ "${prun:-0}" -lt 1 ] && alert "D production runner is not running"
  [ "${pfeed:-0}" -lt 1 ] && alert "D production feeder is not running"
  [ "${perr:-0}" -gt "$base_perr" ] && alert "D creation: Azure auth/quota/rate errors in $((perr-base_perr)) new sessions"
  [ "${prs:-0}" -ge $((base_prs + 3)) ] && alert "D creation: agents exiting without delivering ($base_prs -> $prs)"
  line="$line | D creation results $pres"
  af=$(grep -vc "content filter" $S/audit_flags.txt 2>/dev/null || echo 0); [ -z "${base_af+x}" ] && base_af=$af
  [ "$af" -gt "$base_af" ] && alert "audit flagged a new delivery: $(grep -v "content filter" $S/audit_flags.txt | tail -1 | cut -c1-160)"
  i=$(ssh -n -o BatchMode=yes rss-d 'df -i /autodl-fs/data | tail -1' 2>/dev/null | awk '{print $4}')
  [ -n "$i" ] && [ "$i" -lt 10000 ] && alert "shared disk file slots low: $i"
  echo "$line | delivered $(grep -c DELIVERED $S/pull_retrofits_gem.log) | files free $i" >> $LOG
  sleep 300
done
