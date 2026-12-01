#!/bin/bash
# quiet_watch.sh: ONE watch for the coordinator. Silent while healthy; EXITS (one notification) on the first thing that
# needs attention, printing what it was. Run with run_in_background; re-launch after handling. Checks every 10 min:
#  - re-score service (orch.py alive, heartbeat < 45 min, new PROBLEM lines other than known 898c69ae dup)
#  - release loop alive (loop4/loop5 scripts) until 20:00Z
#  - VM agents: new OUT.md sections whose title has REQUEST / DECISION / LOOP STOPPED / BLOCKED / DONE, or loop gone
#  - VMs: unreachable twice in a row, load > 1.6x cores twice in a row, memory or disk > 92%
SP=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
REG=$SP/vmagent/agents.tsv; L=$SP/l1rs; S="ssh -n -o BatchMode=yes -o ConnectTimeout=20"
FLEET=/home/test/rss_coordinator/tools/fleet.tsv; ASTOP=/home/test/rss_coordinator/autoscale_stopped.txt   # ops 2026-11-14: spot runners + autoscale
h(){ local v=$1; [[ $v == rss-* ]] || v=rss-fix-$v; z=$(awk -v v=$v '$1==v{print $2}' $FLEET 2>/dev/null); [ -n "$z" ] || { case $1 in l4|l4b) z=asia-southeast1-a;; *) z=asia-southeast1-c;; esac; }; echo "$v.$z.domino-514406"; }
SEEN=$SP/vmagent/.seen_sections; touch $SEEN
SHIM0=$(wc -l < $L/shim.log)
declare -A unr hot lastp
while true; do
  out=""
  pgrep -f "^python3 orch.py" >/dev/null || [ -e $L/STOP ] || out+="RESCORE orch.py not running\n"
  hb=$(stat -c %Y $L/heartbeat 2>/dev/null || echo 0); [ $(( $(date +%s) - hb )) -gt 2700 ] && out+="RESCORE heartbeat stale >45 min\n"
  n=$(wc -l < $L/shim.log); p=$(tail -n +$((SHIM0+1)) $L/shim.log | grep -E "PROBLEM|Traceback" | grep -v 898c69ae | grep -v BACKUP_MOVE | head -3); SHIM0=$n
  [ -n "$p" ] && out+="RESCORE: $p\n"
  { [ $(date -u +%s) -lt $(date -u -d 2026-11-15T18:00:00Z +%s) ]; } && ! pgrep -f "release/scripts/loop[0-9]*.sh" >/dev/null && out+="RELEASE loop not running\n"
  newk=""
  while IFS=$'\t' read -r vm name; do
    [ -z "$vm" ] && continue
    r=$(timeout 40 $S $(h $vm) "grep '^## ' ~/rss/agents/$name/OUT.md 2>/dev/null; pgrep -f '[v]m_agent.py $name( |$)' >/dev/null || { d=~/rss/agents/$name; if [ ! -e \$d/STOP ] && { [ ! -e \$d/DONE ] || [ \$d/inbox.md -nt \$d/DONE ]; }; then echo \"## NOLOOP-UNREAD \$(date -u +%H)\"; fi; }" 2>/dev/null)
    while IFS= read -r l; do [ -z "$l" ] && continue; k="$vm/$name/$(echo "$l" | sed -E "s/^## [0-9]{4}-[0-9]{2}-[0-9]{2}[T ]?[0-9]{2}:[0-9]{2}Z //")"; grep -qxF "$k" $SEEN && continue; newk+="$k"$'\n'
      case $name in pool*) pat="BLOCKED|NOLOOP|denied|PROBLEM";; *) pat="REQUEST|DECISION|WAITING|idle|LOOP STOPPED|BLOCKED|DONE|NOLOOP|denied|PROBLEM|relay";; esac; echo "$l" | grep -qiE "$pat" && out+="AGENT $name@$vm: $l\n"; done <<< "$r"
  done < $REG
  for vm in l4 l4b l4d l4e l4f l4g l4h l4i l4j l4k $(awk '$3=="spot"{print $1}' $FLEET 2>/dev/null); do
    [[ $vm == rss-* ]] && full=$vm || full=rss-fix-$vm; grep -qx "$full" $ASTOP /home/test/rss_coordinator/tools/autoscale_nostart.txt 2>/dev/null && continue   # stopped by autoscale.sh or on purpose
    r=$(timeout 40 $S $(h $vm) 'echo $(nproc) $(cut -d" " -f1 /proc/loadavg) $(free | awk "/Mem:/{printf \"%d\", 100*\$3/\$2}") $(df --output=pcent / | tail -1 | tr -dc 0-9)' 2>/dev/null)
    if [ -z "$r" ] && [[ $vm == rss-pool-* ]]; then continue; fi   # spot: preemption/stop is expected (autoscale restarts)
    if [ -z "$r" ]; then unr[$vm]=$(( ${unr[$vm]:-0}+1 )); [ ${unr[$vm]} -ge 2 ] && out+="VM $vm unreachable twice\n"; continue; fi
    unr[$vm]=0; set -- $r
    if awk -v l=$2 -v c=$1 'BEGIN{exit !(l/c>1.6)}'; then hot[$vm]=$(( ${hot[$vm]:-0}+1 )); else hot[$vm]=0; fi
    [ ${hot[$vm]} -ge 2 ] && out+="VM $vm load $2/$1 twice\n"
    [ "$3" -gt 92 ] && out+="VM $vm memory $3%\n"; [ "$4" -gt 92 ] && out+="VM $vm disk $4%\n"
  done
  if [ -n "$out" ]; then now=$(date +%s)
    while IFS= read -r m; do [ -z "$m" ] && continue
      [ $(( now - ${lastp[$m]:-0} )) -gt 3600 ] && { echo "$(date -u +%H:%MZ) $m"; lastp[$m]=$now; }
    done <<< "$(printf "%b" "$out")"
  fi
  [ -n "$newk" ] && printf '%s' "$newk" >> $SEEN   # mark seen only AFTER the pass printed (a kill mid-pass no longer loses headers)
  sleep 600
done
