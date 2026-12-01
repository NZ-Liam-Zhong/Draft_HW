#!/bin/bash
# Overnight orchestrator for the 30-scene doability sample (2026-11-12). Every 3 minutes:
#  1. Level 2 result NOT SHOWN / PARTIAL  -> start Level 2a for that scene (once) on the VM with the most free slots.
#  2. Level 1 result GOAL VALID with no Level 2 yet (anywhere) -> start Level 2 (once).
#  3. A VM with no doability session running for 3 checks in a row (~9 min) and nothing routed to it -> STOP it
#     (no idle GPU billing; disks and results are kept).
#  4. Write ~/Desktop/doability_status.txt: every scene's latest L1 / L2 / L2a verdict from all VMs.
# Never starts a scene twice (state in overnight_state.txt). Logs to overnight.log.
P=domino-514406
HERE=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/gcp_runner
ST=$HERE/overnight_state.txt; touch $ST
VMS="rss-fix-l4:asia-southeast1-a:4 rss-fix-l4b:asia-southeast1-a:4 rss-fix-l4c:asia-southeast1-b:8 rss-fix-l4d:asia-southeast1-c:8"
SAMPLE=$(python3 -c "import csv;print(' '.join(r['scene_id'] for r in csv.DictReader(open('/home/test/Desktop/doability_sample30.csv'))))")
probe='cd ~/rss; for x in $(pgrep -fa "dq.py " | grep -o "dq.py [^ ]*" | cut -d" " -f2); do echo "SID $x"; done; s=$(pgrep -fc "rss/dq.py|dq.py "); h=$(pgrep -fc "^/home/test/rss/isaac/bin/python.real"); echo "RUN $s $h"; for f in doab_level1/*/result.json doab_level2/*/result.json doab_level2a/*/result.json; do [ -f $f ] || continue; l=${f%%/*}; s2=$(basename $(dirname $f)); v=$(python3 -c "import json;r=json.load(open(\"$f\"));print((r.get(\"verdict_line\") or \"?\").replace(\" \",\"_\")[:60]+(\"|HELD\" if r.get(\"held\") else \"\"))" 2>/dev/null); echo "RES $l $s2 $v $(stat -c %Y $f)"; done'
declare -A idle
EXTRA=$(cat $HERE/l1_extra70.txt)
log() { echo "$(date +%H:%M:%S) $*" >> $HERE/overnight.log; }
start_on() {  # level scene minutes -> best VM
  local lvl=$1 sid=$2 mins=$3 best="" bf=-99
  for v in $VMS; do IFS=: read n z cap <<< "$v"
    gcloud compute instances describe $n --project $P --zone $z --format="value(status)" 2>/dev/null | grep -q RUNNING || continue
    h=$(timeout 40 gcloud compute ssh $n --project $P --zone $z --command 'pgrep -fc "rss/dq.py|dq.py "' 2>/dev/null | tail -1)
    [ -z "$h" ] && continue; f=$((cap - h)); [ $f -gt $bf ] && { bf=$f; best=$n:$z; }
  done
  [ -z "$best" ] && { log "no VM for $lvl $sid"; return 1; }
  IFS=: read n z <<< "$best"
  timeout 90 gcloud compute ssh $n --project $P --zone $z --command "cd ~/rss && echo $sid > on_${lvl}_$$.txt && (setsid nohup ~/rss/robosimstudio/.venv/bin/python dqq.py on_${lvl}_$$.txt --keys ~/.claude-rss/k1.env,~/.claude-rss/k2.env --slots 1 --port-base \$((8600 + RANDOM % 300)) --minutes $mins --level $lvl > dqq_on_${lvl}_$$.log 2>&1 < /dev/null &)" >/dev/null 2>&1 \
    && { echo "$lvl $sid" >> $ST; idle[$n]=0; log "started $lvl $sid on $n"; }
}
while true; do
  declare -A L1 L2 L2A T1 T2 T2A
  for v in $VMS; do IFS=: read n z cap <<< "$v"
    gcloud compute instances describe $n --project $P --zone $z --format="value(status)" 2>/dev/null | grep -q RUNNING || continue
    out=$(timeout 60 gcloud compute ssh $n --project $P --zone $z --command "$probe" 2>/dev/null)
    [ -z "$out" ] && continue
    read _ runs holds <<< "$(echo "$out" | grep '^RUN')"
    while read _ lvl sid ver ts; do
      [[ "$ver" == MIGRATED* ]] && continue
      case $lvl in
        doab_level1) [ "${T1[$sid]:-0}" -lt "$ts" ] && { L1[$sid]=$ver; T1[$sid]=$ts; } ;;
        doab_level2) [ "${T2[$sid]:-0}" -lt "$ts" ] && { L2[$sid]=$ver; T2[$sid]=$ts; } ;;
        doab_level2a) [ "${T2A[$sid]:-0}" -lt "$ts" ] && { L2A[$sid]=$ver; T2A[$sid]=$ts; } ;;
      esac
    done <<< "$(echo "$out" | grep '^RES')"
    if [ "${runs:-0}" -eq 0 ] && [ "${holds:-0}" -le 2 ]; then idle[$n]=$(( ${idle[$n]:-0} + 1 )); else idle[$n]=0; fi
    # backfill: once this VM runs no 30-sample session, start extra Level 1 scenes on its free capacity
    busy_sample=0; for x in $(echo "$out" | awk '/^SID/{print $2}'); do case " $SAMPLE " in *" $x "*) busy_sample=1;; esac; done
    if [ $busy_sample -eq 0 ]; then
      room=$(( cap - ${runs:-0} )); batch=""
      for x in $EXTRA; do [ $room -le 0 ] && break; grep -q "^level1x $x$" $ST && continue
        gcloud storage ls gs://rss-frozen1000-sync/to_gcp/doability/$x/isaac/manifest.json >/dev/null 2>&1 || continue
        batch="$batch $x"; room=$((room-1)); done
      if [ -n "$batch" ]; then
        k=$(echo $batch | wc -w)
        timeout 90 gcloud compute ssh $n --project $P --zone $z --command "cd ~/rss && printf '%s\n' $batch > l1x_$$_\$RANDOM.txt && f=\$(ls -t l1x_*.txt | head -1) && (setsid nohup ~/rss/robosimstudio/.venv/bin/python dqq.py \$f --keys ~/.claude-rss/k1.env,~/.claude-rss/k2.env --slots $k --port-base \$((8900 + RANDOM % 90)) --minutes 30 --level level1 > dqq_\${f%.txt}.log 2>&1 < /dev/null &)" >/dev/null 2>&1 \
          && { for x in $batch; do echo "level1x $x" >> $ST; done; idle[$n]=0; log "backfill level1 on $n:$batch"; }
      fi
    fi
  done
  for s in $SAMPLE; do
    if [[ "${L2[$s]}" == NOT_SHOWN* || "${L2[$s]}" == PARTIAL* ]] && ! grep -q "^level2a $s$" $ST && [ -z "${L2A[$s]}" ]; then
      start_on level2a $s 90
    fi
    if [[ "${L1[$s]}" == GOAL_VALID* ]] && [ -z "${L2[$s]}" ] && ! grep -q "^level2 $s$" $ST; then
      start_on level2 $s 60
    fi
  done
  for v in $VMS; do IFS=: read n z cap <<< "$v"
    left=0; for x in $EXTRA; do grep -q "^level1x $x$" $ST || left=$((left+1)); done
    if [ "${idle[$n]:-0}" -ge 3 ] && [ $left -eq 0 ]; then
      gcloud compute instances describe $n --project $P --zone $z --format="value(status)" 2>/dev/null | grep -q RUNNING \
        && gcloud compute instances stop $n --project $P --zone $z --async >/dev/null 2>&1 && log "stopped idle VM $n"
      idle[$n]=0
    fi
  done
  { echo "Doability status $(date '+%Y-%m-%d %H:%M') (scene | Level 1 | Level 2b | Level 2a)"
    for s in $SAMPLE; do printf "%-62s | %-28s | %-28s | %s\n" "$s" "${L1[$s]:--}" "${L2[$s]:--}" "${L2A[$s]:--}"; done
    echo; echo "Extra 70 (Level 1 only):"; n1=0; nv=0
    for s in $EXTRA; do v=${L1[$s]:--}; [ "$v" != "-" ] && n1=$((n1+1)); [[ "$v" == GOAL_VALID* ]] && nv=$((nv+1)); printf "%-62s | %s\n" "$s" "$v"; done
    echo "extra done: $n1/70, goal valid: $nv"
    echo; tail -15 $HERE/overnight.log; } > /home/test/Desktop/doability_status.txt
  unset L1 L2 L2A T1 T2 T2A
  sleep 180
done
