#!/bin/bash
# cost_watch.sh: SOFT API-cost guard (user 2026-11-16: no wasted credits, but never stop development).
# Prints one line per agent that spent more than $DAY in the last 24 h or more than $SESS in one session in the last 24 h.
# Never stops anything; the coordinator decides. Session cost comes from cost.tsv (session n, $, secs) matched to
# sessions/NNN.jsonl mtimes. Run hourly from the monitor; output is deduped per agent per day by the caller.
DAY=${DAY:-40}; SESS=${SESS:-15}
T=~/rss_coordinator/tools; SP=$(grep -oP '^SP=\K\S+' $T/quiet_watch.sh); R=$(eval echo $SP/vmagent/agents.tsv)
h(){ bash -c "source <(sed -n '/^h()/p' $T/agentctl.sh); h $1"; }
for vm in $(awk '{print $1}' $R | sort -u); do
  timeout 40 ssh -n -o BatchMode=yes -o ConnectTimeout=8 $(h $vm) "cd ~/rss/agents 2>/dev/null || exit 0; now=\$(date +%s); for a in */; do a=\${a%/}; f=\$a/cost.tsv; [ -e \$f ] || continue; awk -v a=\$a -v vm=$vm -v now=\$now -v D=$DAY -v S=$SESS -v dir=\$a 'BEGIN{} {n=sprintf(\"%03d\",\$1); cmd=\"stat -c %Y \" dir \"/sessions/\" n \".jsonl 2>/dev/null\"; m=0; cmd | getline m; close(cmd); if (m>0 && now-m<86400){d+=\$2; if(\$2>mx)mx=\$2}} END{if(d>D||mx>S) printf \"COST %s@%s \$%.0f in 24h (max session \$%.0f)\n\", a, vm, d, mx}' \$f; done" 2>/dev/null
done
