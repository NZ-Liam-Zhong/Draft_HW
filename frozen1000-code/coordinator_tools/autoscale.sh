#!/bin/bash
# autoscale.sh -- laptop loop (every 10 min): auto-stop idle VMs, auto-start when the job pool backs up.
#   autoscale.sh [--dry-run] [--once]
# STOP a running rss-fix-*/rss-pool-* VM when ALL hold for 3 checks in a row:
#   15-min load < 20% of cores; no `claude -p` session and no vm_agent.py loop; no pool job claimed by it
#   (bucket lock with its hostname, or a live pool_runner job); no dq/dqq/Isaac process (orch L1 re-scores).
# NEVER stop: rss-fix-l4i (gates/L2), rss-fix-l4m (experiment), the VMs in orch.py's VMS dict + BVM (L1 re-score service),
#   rss-fix-l4d (shared_deploy bucket VM), anything listed in autoscale_keep.txt.
# START when > 4 jobs waited > 10 min (Runner: bash jobs, which the bash runners can take) or the L1 re-score backlog
#   (orch heartbeat want=) > 4: stopped Spot runners (label pool=spot) first, then VMs this script stopped
#   (autoscale_stopped.txt); one VM per 4 waiting jobs. vm_sync.sh after every start (pool_runner waits for it).
# Each cycle also runs vm_sync.sh on running Spot runners (shared_deploy.py does not know them).
# CPU runners (label pool=cpu, rss-pool-c*, 2026-11-15): same idle-stop rules (2 checks); kept idle only while cpu-class
#   jobs are queued; started (cap 3) when cpu-class jobs waited > 10 min. Job classes come from `pool_runner.sh classify`
#   run on $BVM over a copy of the queue; cpu-class jobs don't count toward GPU Spot demand.
# Log: ~/rss_coordinator/autoscale.log. STOP file: ~/rss_coordinator/autoscale.STOP
set -u
T=~/rss_coordinator/tools; LOG=~/rss_coordinator/autoscale.log; STATE=~/rss_coordinator/autoscale_state.tsv
KEEP=$T/autoscale_keep.txt; STOPPED=~/rss_coordinator/autoscale_stopped.txt; touch $STATE $STOPPED $KEEP
ORCH=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/l1rs/orch.py
HB=$(dirname $ORCH)/heartbeat
P="--project domino-514406"; S="ssh -o BatchMode=yes -o ConnectTimeout=20"; BVM=rss-fix-l4d.asia-southeast1-c.domino-514406
DRY=0; ONCE=0; for a in "$@"; do [ $a = --dry-run ] && DRY=1; [ $a = --once ] && ONCE=1; done
log(){ echo "$(date -u +%FT%TZ) $([ $DRY = 1 ] && echo '[dry] ')$*" | tee -a $LOG; }
fixed_keep(){  # never-stop set
  echo rss-fix-l4i rss-fix-l4m rss-fix-l4d
  python3 -c "import ast,sys; t=ast.parse(open('$ORCH').read())
for n in t.body:
  if isinstance(n,ast.Assign) and getattr(n.targets[0],'id','') in ('VMS','BVM'):
    v=ast.literal_eval(n.value); print(' '.join(x for x in (v if isinstance(v,dict) else [v]) if not x.startswith('rss-pool-')))"   # spot runners: guarded by the dq/claude checks instead
  grep -v '^#' $KEEP | awk '{print $1}'
}
fallback_stop(){  # gcloud unusable (e.g. expired auth): stop idle Spot runners from inside via ssh; cannot START anything
  local i vm host r n
  for vm in $(seq -f rss-pool-s%g 16) $(seq -f rss-pool-c%g 3); do
    host=$(awk -v v="$vm" 'tolower($1)=="host" && index($2, v".")==1 {print $2; exit}' ~/.ssh/config); [ -n "$host" ] || continue
    r=$(timeout 30 ssh -n -o BatchMode=yes -o ConnectTimeout=8 $host 'echo $(( $(pgrep -fc "[c]laude -p") + $(pgrep -fc "[d]qq?\.py|[i]saac/bin/python|[k]it/python") + $(ls ~/rss/pool_runner/run 2>/dev/null | wc -l) ))' 2>/dev/null)
    [ -z "$r" ] && continue   # already stopped / unreachable
    n=$(awk -v v=$vm '$1==v{print $2}' $STATE); n=${n:-0}; [ "$r" = 0 ] && n=$((n+1)) || n=0
    grep -v "^$vm	" $STATE > $STATE.tmp; printf "%s\t%s\n" $vm $n >> $STATE.tmp; mv $STATE.tmp $STATE
    [ $n -ge 2 ] || continue
    log "FALLBACK STOP $vm via in-VM shutdown (idle 2 checks, gcloud unavailable)"
    [ $DRY = 1 ] || { timeout 30 ssh -n -o BatchMode=yes $host 'sudo shutdown -h now' >/dev/null 2>&1; grep -v "^$vm	" $STATE > $STATE.tmp; printf "%s\t0\n" $vm >> $STATE.tmp; mv $STATE.tmp $STATE; }
  done
}
cycle(){
  local keep inv vm z st lab cores l15 cl ag dq pr idle n locks q want waiting need started
  keep=" $(fixed_keep | tr '\n' ' ') "
  inv=$(timeout 120 gcloud compute instances list $P --filter='name~^rss-' --format='value(name,zone.basename(),status,labels.pool)') || { log "PROBLEM gcloud list failed (auth?) -> ssh fallback stop for Spot runners"; fallback_stop; return; }
  inv=$(grep -E '^rss-(fix|pool)-' <<< "$inv"); [ -n "$inv" ] || { log "PROBLEM empty VM inventory"; return; }
  locks=$(timeout 300 $S $BVM 'for l in $(gsutil ls "gs://rss-frozen1000-sync/jobpool/claimed/*.lock" 2>/dev/null); do gsutil cat $l 2>/dev/null | head -1; done' 2>/dev/null)
  # queue lines: "<bash|llm> <age_s> <cpu|gpu>" (class from pool_runner.sh classify, run on BVM over a local copy of the queue)
  timeout 60 scp -q -o BatchMode=yes $T/pool_runner.sh ${BVM}:/tmp/rss_autoscale_pool_runner.sh 2>/dev/null
  q=$(timeout 600 $S $BVM 'bash -s' 2>/dev/null <<'REMOTE'
D=$(mktemp -d); now=$(date +%s); B=gs://rss-frozen1000-sync/jobpool/queue
gsutil -m -q cp "$B/*.md" $D/ 2>/dev/null
[ -f /tmp/rss_autoscale_pool_runner.sh ] && bash /tmp/rss_autoscale_pool_runner.sh classify --fetch --cache /tmp/rss_autoscale_classcache $D/*.md > $D/.cls 2>/dev/null
gsutil ls -l "$B/*.md" 2>/dev/null | awk '$3~/gs:/{print $2, $3}' | while read t u; do n=${u##*/}; [ -f $D/$n ] || continue
  a=$(( now - $(date -d $t +%s) )); c=$(awk -v f=$D/$n '$3==f{print $1; exit}' $D/.cls 2>/dev/null)
  grep -qiE '^Runner:\s*bash' $D/$n && echo bash $a ${c:-gpu} || echo llm $a ${c:-gpu}; done
rm -rf $D
REMOTE
)
  waiting=$(awk '$1=="bash" && $3!="cpu" && $2>600' <<< "$q" | wc -l); local llmw=$(awk '$1=="llm" && $2>600' <<< "$q" | wc -l)
  local bashq=$(awk '$1=="bash" && $3!="cpu"' <<< "$q" | wc -l)   # any age: Spot runners are never stopped while a bash job waits
  local cpuw=$(awk '$1=="bash" && $3=="cpu" && $2>600' <<< "$q" | wc -l) cpuq=$(awk '$1=="bash" && $3=="cpu"' <<< "$q" | wc -l)
  log "cpu-class bash jobs: queued=$cpuq waiting>10min=$cpuw"
  want=$(grep -oP 'want=\K[0-9]+' $HB 2>/dev/null || echo 0)
  # 2026-11-17: the orch's queued-but-not-launched backlog (st.pend) is real L1 demand too (the full re-score queues ~1000)
  pend=$(python3 -c "import json;print(len(json.load(open('$(dirname $ORCH)/orch_state.json')).get('pend',[])))" 2>/dev/null || echo 0); want=$(( want + pend ))
  log "cycle: queue>10min bash=$waiting llm-only=$llmw (bash runners skip llm-only); L1 want=$want"
  # cost guard (user 2026-11-15): keep only as many IDLE Spot runners as the demand needs (~2 jobs per runner)
  local busy_spots=$(grep -c '^rss-pool-' <<< "$(sort -u <<< "$locks")")
  local spot_need=$(( (bashq + 1) / 2 + (want + 1) / 2 ))
  local idle_budget=$(( spot_need - busy_spots )); [ $idle_budget -lt 0 ] && idle_budget=0
  log "cost guard: spot_need=$spot_need busy_spots=$busy_spots idle_budget=$idle_budget"
  # ---- stop side
  while read -r vm z st lab; do
    [ "$st" = RUNNING ] || continue
    if [[ "$keep" == *" $vm "* ]]; then continue; fi
    r=$(timeout 60 $S -n $vm.$z.domino-514406 'echo $(nproc) $(cut -d" " -f3 /proc/loadavg) $(pgrep -fc "[c]laude -p") $(pgrep -fc "[v]m_agent.py") $(pgrep -fc "[d]qq?\.py|[i]saac/bin/python|[k]it/python") $(for f in ~/rss/pool_runner/run/*.pid; do [ -e $f ] && kill -0 $(cat $f) 2>/dev/null && echo x; done | wc -l)' 2>/dev/null)
    [ -z "$r" ] && { log "$vm unreachable (no action)"; continue; }
    set -- $r; cores=$1 l15=$2 cl=$3 ag=$4 dq=$5 pr=$6
    grep -qx "$vm" <<< "$locks" && pr=$((pr+1))
    idle=0
    if [ "$lab" = cpu ]; then [ $pr = 0 ] && [ $cpuq -gt 0 ] && { cl=keep; log "$vm (cpu) kept: $cpuq cpu job(s) queued"; }
    elif [[ $vm == rss-pool-* ]] && [ $pr = 0 ] && [ $dq = 0 ] && [ $idle_budget -gt 0 ]; then
      idle_budget=$((idle_budget-1)); cl=keep; log "$vm kept idle for demand (bash=$bashq L1 want=$want)"
    fi
    awk -v l=$l15 -v c=$cores 'BEGIN{exit !(l < 0.2*c)}' && [ $cl = 0 ] && [ $ag = 0 ] && [ $dq = 0 ] && [ $pr = 0 ] && idle=1
    n=$(awk -v v=$vm '$1==v{print $2}' $STATE); n=${n:-0}; [ $idle = 1 ] && n=$((n+1)) || n=0
    grep -v "^$vm	" $STATE > $STATE.tmp; printf "%s\t%s\n" $vm $n >> $STATE.tmp; mv $STATE.tmp $STATE
    log "$vm load15=$l15/$cores claude=$cl agentloop=$ag dq/isaac=$dq pooljobs=$pr idle_checks=$n"
    local need_checks=3; [[ $vm == rss-pool-* ]] && need_checks=2   # Spot: stop after ~20 min idle
    if [ $n -ge $need_checks ]; then
      busy=$(timeout 60 $S -n $vm.$z.domino-514406 'echo $(( $(pgrep -fc "[c]laude -p") + $(pgrep -fc "[d]qq?\.py|[i]saac/bin/python|[k]it/python") + $(ls ~/rss/pool_runner/run 2>/dev/null | wc -l) ))' 2>/dev/null)
      [ "${busy:-1}" = 0 ] || { log "$vm not stopped: busy at re-check ($busy)"; continue; }
      log "STOP $vm ($z): idle 3 checks"
      if [ $DRY = 0 ]; then timeout 300 gcloud compute instances stop $vm --zone $z $P >> $LOG 2>&1 < /dev/null && { grep -qx $vm $STOPPED || echo $vm >> $STOPPED; }
        grep -v "^$vm	" $STATE > $STATE.tmp; printf "%s\t0\n" $vm >> $STATE.tmp; mv $STATE.tmp $STATE; fi
    fi
  done <<< "$inv"
  # ---- start side: cpu runners (cap 3), then GPU runners
  local cpu_run=$(awk '$3=="RUNNING" && $4=="cpu"' <<< "$inv" | wc -l) cneed=0 cstarted=0
  [ $cpuw -gt 0 ] && cneed=$(( (cpuw + 5) / 6 ))
  for cand in $(awk '$3!="RUNNING" && $4=="cpu"{print $1":"$2}' <<< "$inv"); do
    [ $cstarted -ge $cneed ] && break
    [ $(( cpu_run + cstarted )) -ge 3 ] && { log "cpu cap 3 reached"; break; }
    vm=${cand%%:*}; z=${cand##*:}; grep -qx "$vm" $T/autoscale_nostart.txt && continue
    log "START $vm ($z, cpu): cpu jobs waiting=$cpuw"; cstarted=$((cstarted+1)); [ $DRY = 1 ] && continue
    timeout 600 gcloud compute instances start $vm --zone $z $P >> $LOG 2>&1 || { log "PROBLEM start $vm failed (capacity?)"; continue; }
    grep -vx $vm $STOPPED > $STOPPED.tmp; mv $STOPPED.tmp $STOPPED
    for i in $(seq 20); do timeout 30 $S $vm.$z.domino-514406 true 2>/dev/null && break; sleep 15; done
    log "vm_sync $vm: $(bash $T/vm_sync.sh $vm 2>&1 | tail -1)"
  done
  need=$(( (waiting + 3) / 4 )); [ $waiting -gt 4 ] || need=0
  [ $want -gt 4 ] && [ $need -lt 1 ] && need=$(( (want + 7) / 8 ))
  [ $need -gt 0 ] || return 0
  started=0
  for cand in $(awk '$3!="RUNNING" && $4=="spot"{print $1":"$2}' <<< "$inv") $(awk 'NR==FNR{ok[$1]=1; next} $3=="TERMINATED" && $4!="spot" && $4!="cpu" && ok[$1]{print $1":"$2}' $STOPPED - <<< "$inv"); do
    [ $started -ge $need ] && break
    vm=${cand%%:*}; z=${cand##*:}; [ $vm = rss-fix-l4m ] && continue
    [[ $vm == rss-pool-* ]] && [ $(( $(awk '$3=="RUNNING" && $4=="spot"' <<< "$inv" | wc -l) + started )) -ge 16 ] && { log "spot cap 16 reached"; continue; }
    grep -qx "$vm" $T/autoscale_nostart.txt && continue   # stopped on purpose (consolidation)
    log "START $vm ($z): bash queue=$waiting L1 want=$want"
    started=$((started+1)); [ $DRY = 1 ] && continue
    timeout 600 gcloud compute instances start $vm --zone $z $P >> $LOG 2>&1 || { log "PROBLEM start $vm failed (capacity?)"; continue; }
    grep -vx $vm $STOPPED > $STOPPED.tmp; mv $STOPPED.tmp $STOPPED
    for i in $(seq 20); do timeout 30 $S $vm.$z.domino-514406 true 2>/dev/null && break; sleep 15; done
    log "vm_sync $vm: $(bash $T/vm_sync.sh $vm 2>&1 | tail -1)"
  done
}
sync_spots(){
  local vms; vms=$(timeout 120 gcloud compute instances list $P --filter='(labels.pool=spot OR labels.pool=cpu) AND status=RUNNING' --format='value(name)' 2>/dev/null) \
    || vms=$(for v in $(seq -f rss-pool-s%g 16) $(seq -f rss-pool-c%g 3); do h=$(awk -v v="$v" 'tolower($1)=="host" && index($2, v".")==1 {print $2; exit}' ~/.ssh/config); [ -n "$h" ] && timeout 15 ssh -n -o BatchMode=yes -o ConnectTimeout=8 $h true 2>/dev/null && echo $v; done)   # gcloud down: reachable runners
  for vm in $vms; do
    r=$(bash $T/vm_sync.sh $vm --check 2>&1); grep -q '^DRIFT' <<< "$r" || continue
    log "spot drift on $vm: $(grep -c ^DRIFT <<< "$r") file(s)"; [ $DRY = 1 ] && continue
    log "vm_sync $vm: $(bash $T/vm_sync.sh $vm 2>&1 | tail -1)"
  done
}
exec 8> ~/rss_coordinator/.autoscale.flock; flock -n 8 || { echo "autoscale already running"; exit 1; }
while true; do
  [ -e ~/rss_coordinator/autoscale.STOP ] && { log "STOP file; exit"; exit 0; }
  cycle; sync_spots
  # hourly Spot cost log (est. $0.70/h per running Spot runner)
  if [ $(( $(date +%s) - $(stat -c %Y ~/rss_coordinator/spot_cost.log 2>/dev/null || echo 0) )) -ge 3600 ]; then
    ns=$(timeout 120 gcloud compute instances list $P --filter='labels.pool=spot AND status=RUNNING' --format='value(name)' | wc -l)
    nc=$(timeout 120 gcloud compute instances list $P --filter='labels.pool=cpu AND status=RUNNING' --format='value(name)' | wc -l)
    echo "$(date -u +%FT%H:%MZ) spot_running=$ns cpu_running=$nc est_usd_per_h=$(awk -v n=$ns -v c=$nc 'BEGIN{printf "%.2f", n*0.70+c*0.30}')" >> ~/rss_coordinator/spot_cost.log
  fi
  [ $ONCE = 1 ] && exit 0; sleep 600
done
