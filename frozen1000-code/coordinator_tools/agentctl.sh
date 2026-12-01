#!/bin/bash
# agentctl.sh: coordinator helper for VM agents (vm_agent.py).
#   agentctl.sh start VM NAME KEYNO [BUDGET]   (PROMPT.md must already be in ~/rss/agents/NAME on VM)
#   agentctl.sh send  VM NAME "message"        append to inbox.md
#   agentctl.sh out   VM NAME [N]              last N lines of OUT.md
#   agentctl.sh stat  VM NAME                  loop.log tail + cost
#   agentctl.sh stop  VM NAME                  touch STOP (ends after the current session)
#   agentctl.sh poll                           (Monitor) print new OUT.md section headers from all agents every 5 min
S="ssh -o BatchMode=yes -o ConnectTimeout=20"
h(){ case $1 in l4|l4b) z=a;; *) z=c;; esac; echo "rss-fix-$1.asia-southeast1-$z.domino-514406"; }
REG=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/vmagent/agents.tsv   # vm<TAB>name
case $1 in
 start) timeout 30 $S $(h $2) "mkdir -p ~/rss/agents/$3 && echo $4 > ~/rss/agents/$3/.keyno && test -s ~/rss/agents/$3/PROMPT.md && cd ~/rss && setsid nohup python3 ~/rss/vm_agent.py $3 --key ~/.claude-rss/k$4.env --budget-usd ${5:-0} >> ~/rss/agents/$3/nohup.log 2>&1 < /dev/null & sleep 2; pgrep -fa '[v]m_agent.py $3( |$)'"
        grep -q "^$2	$3$" $REG 2>/dev/null || printf "%s\t%s\n" $2 $3 >> $REG ;;
 send)  # 2026-11-15: a message to a DONE/stopped agent must wake it (DONE agents never read their inbox)
        k=$($S $(h $2) "cat ~/rss/agents/$3/.keyno 2>/dev/null; rm -f ~/rss/agents/$3/DONE ~/rss/agents/$3/STOP; pgrep -f '[v]m_agent.py $3( |$)' >/dev/null && echo ALIVE" 2>/dev/null)
        printf '\n## %s coordinator\n%s\n' "$(date -u +%FT%H:%MZ)" "$4" | $S $(h $2) "cat >> ~/rss/agents/$3/inbox.md"
        grep -q ALIVE <<< "$k" || { kn=$(head -1 <<< "$k" | grep -oE '^[0-9]+$'); bash $0 start $2 $3 ${kn:-1} >/dev/null 2>&1; echo "woke $3 on $2 (key k${kn:-1})"; } ;;
 out)   $S $(h $2) "tail -n ${4:-40} ~/rss/agents/$3/OUT.md" ;;
 stat)  $S $(h $2) "tail -3 ~/rss/agents/$3/loop.log; awk -F'\t' '{s+=\$2} END{printf \"cost \$%.2f over %d sessions\n\", s, NR}' ~/rss/agents/$3/cost.tsv 2>/dev/null; pgrep -fa '[v]m_agent.py $3( |$)' | head -1" ;;
 stop)  $S $(h $2) "touch ~/rss/agents/$3/STOP" ;;
 poll)  declare -A seen
        while true; do
          while IFS=$'\t' read -r vm name; do
            [ -z "$vm" ] && continue
            r=$($S $(h $vm) "grep -n '^## ' ~/rss/agents/$name/OUT.md 2>/dev/null; test -e ~/rss/agents/$name/DONE && echo DONE; pgrep -f '[v]m_agent.py $name( |$)' >/dev/null || echo NOLOOP" 2>/dev/null)
            [ -z "$r" ] && { echo "UNREACHABLE $vm $name"; continue; }
            while IFS= read -r l; do k="$vm/$name/$l"; [ -n "${seen[$k]}" ] && continue; seen[$k]=1
              [ -n "$FIRST_DONE" ] && echo "AGENT $name@$vm: $l"; done <<< "$r"
          done < $REG
          FIRST_DONE=1; sleep 300
        done ;;
esac
