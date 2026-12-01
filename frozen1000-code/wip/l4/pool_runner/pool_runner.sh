#!/bin/bash
# pool_runner.sh -- no-LLM runner for the frozen-1000 job pool (POOL.md "Running"), runs ON a VM.
#   pool_runner.sh loop      main loop (install: nohup + crontab @reboot; see install at bottom)
#   pool_runner.sh once      one claim/run pass in the foreground (tests)
#   pool_runner.sh status    show own running jobs
# Takes ONLY jobs whose .md has a line "Runner: bash" (sections ## Setup / ## Run / ## Output are plain shell,
# run verbatim; optional "Timeout: <min>" (default 240) and "Success: <shell test, run in the job dir>").
# "Result: self" = the job uploads its own out/<owner>/<id>/RESULT.md (first line DONE/FAILED): Output section is NOT run,
# success = that line, and the runner writes RUNNER.md (+ runner_*.log) beside it instead of RESULT.md.
# Jobs without that line are left for the LLM runner agents.
# Claim: gsutil cp -n (+ if-generation-match:0) of a lock holding $NAME, read back, then mv queue->claimed.
# Limits: running jobs < nproc/4 and 1-min load < 1.2*nproc before each claim.
# Start-up: waits for ~/rss/.vm_sync_ok newer than boot (vm_sync.sh writes it), then requeues any claims
# that hold this runner's name (left by preemption/restart). STOP file: ~/rss/pool_runner/STOP.
set -u
B=gs://rss-frozen1000-sync/jobpool
NAME=$(hostname)
R=~/rss/pool_runner; mkdir -p $R/run $R/logs
LOG=$R/runner.log
NP=$(nproc); MAXPAR=$(( NP / 4 )); [ $MAXPAR -ge 1 ] || MAXPAR=1
LOADMAX=$(awk -v n=$NP 'BEGIN{print 1.2*n}')
# optional per-VM config (fixed VMs): MAXJOBS, LOAD15_FRAC (claim only while 15-min load < frac*cores), HOLD_FILES (space-separated
# paths; any present -> no claims), GATE_PGREP (pgrep -f regex; a match -> no claims). Spot runners have no config file.
MAXJOBS=""; LOAD15_FRAC=""; HOLD_FILES=""; GATE_PGREP=""
[ -f $R/config ] && . $R/config
[ -n "$MAXJOBS" ] && MAXPAR=$MAXJOBS
SHARED="isaac_doab/doab_eval.py isaac_doab/level1.py isaac_doab/twin_info.py isaac_doab/measure_start.py isaac_doab/level2/level2.py isaac_doab/level2/mech_runtime.py isaac_doab/level2/planner.py isaac_doab/level2/planner_lib.py isaac_doab/level2/primitives.py isaac_doab/level2/gripper.py robosimstudio/robosimstudio/scene/mechanisms.py robosimstudio/robosimstudio/core/mechanisms.py robosimstudio/robosimstudio/scene/entity.py robosimstudio/robosimstudio/domains/rigid/entity.py isaac_doab/level2gap/gap_connector.py isaac_doab/level2gap/mech_prims.py isaac_doab/level2gap/run_gap.py isaac_doab/level2gap/batch_gap.py"
log(){ echo "$(date -u +%FT%TZ) $*" >> $LOG; }
nrun(){ local n=0 f; for f in $R/run/*.pid; do [ -e "$f" ] && kill -0 "$(cat $f)" 2>/dev/null && n=$((n+1)); done; echo $n; }
section(){ awk -v s="$2" 'BEGIN{IGNORECASE=1} /^## /{on=(tolower($0) ~ "^## *" tolower(s))?1:0; next} on' "$1"; }

requeue_own(){
  local l j
  for l in $(gsutil ls "$B/claimed/*.lock" 2>/dev/null); do
    [ "$(gsutil cat $l 2>/dev/null | head -1)" = "$NAME" ] || continue
    j=$(basename $l .lock)
    [ -e $R/run/$j.pid ] && kill -0 "$(cat $R/run/$j.pid)" 2>/dev/null && continue
    if gsutil -q stat $B/claimed/$j; then gsutil -q mv $B/claimed/$j $B/queue/$j && log "REQUEUE $j (own stale claim)"; fi
    gsutil -q rm $l; rm -f $R/run/$j.pid
  done
}

claim(){  # $1 job name; returns 0 if we own it and moved it to claimed/
  local j=$1 t; t=$(mktemp); echo "$NAME" > $t
  gsutil -q -h x-goog-if-generation-match:0 cp -n $t $B/claimed/$j.lock 2>/dev/null; rm -f $t
  [ "$(gsutil cat $B/claimed/$j.lock 2>/dev/null | head -1)" = "$NAME" ] || return 1
  if ! gsutil -q mv $B/queue/$j $B/claimed/$j 2>/dev/null; then gsutil -q rm $B/claimed/$j.lock; return 1; fi
  return 0
}

run_job(){  # runs in background; $1 job name, $2 local copy of the .md
  local j=$1 md=$2 base owner id W T0 rc_s=0 rc_r=0 rc_o=0 to=0 tmin succ=NA pid t
  base=${j%.md}; owner=$(echo $base | cut -d_ -f2); id=$(echo $base | cut -d_ -f3-)
  W=~/rss/pool/${owner}_$id; mkdir -p $W; L=$R/logs/$base; mkdir -p $L
  self=0; grep -qiE '^Result:\s*self' $md && self=1
  tmin=$(grep -m1 -oiP '^Timeout:\s*\K[0-9]+' $md || echo 240)
  section $md setup > $L/setup.sh; section $md run > $L/run.sh; section $md output > $L/output.sh
  T0=$(date +%s); log "START $j timeout=${tmin}m"
  (cd $W && bash -e $L/setup.sh) > $L/setup.log 2>&1 || rc_s=$?
  if [ $rc_s -eq 0 ]; then
    (cd $W && exec setsid bash $L/run.sh) > $L/run.log 2>&1 & pid=$!
    t=$(( T0 + tmin*60 ))
    while kill -0 $pid 2>/dev/null; do
      if [ $(date +%s) -ge $t ]; then to=1; kill -TERM -- -$pid 2>/dev/null; sleep 30; kill -KILL -- -$pid 2>/dev/null; break; fi
      sleep 15
    done
    wait $pid; rc_r=$?; [ $to = 1 ] && rc_r=124
    if [ $self = 1 ]; then  # job uploads its own RESULT.md (first line contains DONE or FAILED)
      first=$(gsutil cat $B/out/$owner/$id/RESULT.md 2>/dev/null | head -1); echo "job RESULT.md: $first" > $L/output.log
      echo "$first" | grep -q DONE && ! echo "$first" | grep -q FAILED || rc_o=1
    else (cd $W && bash $L/output.sh) > $L/output.log 2>&1 || rc_o=$?; fi
    st=$(grep -m1 -oiP '^Success:\s*\K.*' $md)
    if [ -n "$st" ]; then (cd $W && bash -c "$st") >/dev/null 2>&1 && succ=yes || succ=no; fi
  fi
  local ok=0; [ $rc_s -eq 0 ] && [ $rc_r -eq 0 ] && [ $rc_o -eq 0 ] && [ "$succ" != no ] && ok=1
  { echo "# RESULT $base"; echo "runner: $NAME (pool_runner.sh, no LLM)"; echo "status: $([ $ok = 1 ] && echo OK || echo FAILED)"
    echo "rc: setup=$rc_s run=$rc_r output=$rc_o timed_out=$to success_test=$succ"
    echo "runtime_s: $(( $(date +%s) - T0 ))  start: $(date -u -d @$T0 +%FT%TZ)  end: $(date -u +%FT%TZ)"
    echo "## input md5s (job dir, depth 1)"; (cd $W && find . -maxdepth 1 -type f -exec md5sum {} + 2>/dev/null | head -50)
    echo "## live toolkit md5s on runner"; (cd ~/rss && for f in $SHARED; do [ -f $f ] && echo "$(md5sum < $f | cut -c1-8) $f"; done)
    echo "## anomalies"; [ $rc_s -ne 0 ] && { echo "setup failed:"; tail -15 $L/setup.log; }
    [ $to = 1 ] && echo "run timed out after ${tmin} min (process group killed)"
    echo "## run.log tail"; tail -20 $L/run.log 2>/dev/null; echo "## output.log tail"; tail -10 $L/output.log 2>/dev/null
  } > $L/RESULT.md
  if [ $self = 1 ]; then cp $L/RESULT.md $L/RUNNER.md; gsutil -q cp $L/RUNNER.md $B/out/$owner/$id/RUNNER.md 2>>$LOG
     gsutil -q cp $L/setup.log $B/out/$owner/$id/runner_setup.log 2>>$LOG; gsutil -q cp $L/run.log $B/out/$owner/$id/runner_run.log 2>>$LOG
  else gsutil -q cp $L/RESULT.md $L/setup.log $L/run.log $L/output.log $B/out/$owner/$id/ 2>>$LOG; fi
  local dest=$j; [ $ok = 1 ] || dest=FAILED_$j
  gsutil -q mv $B/claimed/$j $B/done/$dest && gsutil -q rm $B/claimed/$j.lock
  log "END $j -> done/$dest ($(( $(date +%s) - T0 ))s)"; rm -f $R/run/$j.pid
}

pass(){  # one scheduling pass: fresh copy of the whole queue each pass (no name cache: owners rewrite jobs in place)
  local j md load g Q=$R/qcache
  [ -e $R/HOLD_SYNC ] && { log "HOLD_SYNC present (vm_sync found toolkit md5 mismatch): not claiming"; return 0; }
  rm -rf $Q; mkdir -p $Q; gsutil -m -q cp "$B/queue/*.md" $Q/ 2>/dev/null
  for j in $(gsutil ls -l "$B/queue/*.md" 2>/dev/null | awk '$3 ~ /gs:/{n=$3; sub(/.*\//,"",n); p=n; sub(/_.*/,"",p); print p" "$2" "n}' | sort -k1,1n -k2,2 | awk '{print $3}'); do
    [ -f $Q/$j ] && grep -qiE '^Runner:\s*bash' $Q/$j || continue
    load=$(cut -d' ' -f1 /proc/loadavg)
    [ $(nrun) -lt $MAXPAR ] || return 0
    awk -v l=$load -v m=$LOADMAX 'BEGIN{exit !(l<m)}' || { log "load $load >= $LOADMAX, not claiming"; return 0; }
    g=$(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits 2>/dev/null | head -1 | awk -F', ' '{printf "%d", 100*$1/$2}')
    [ "${g:-0}" -lt 75 ] || { log "GPU memory ${g}% >= 75, not claiming"; return 0; }
    if [ -n "$LOAD15_FRAC" ] && ! awk -v l=$(cut -d' ' -f3 /proc/loadavg) -v f=$LOAD15_FRAC -v n=$NP 'BEGIN{exit !(l < f*n)}'; then log "15-min load above ${LOAD15_FRAC}x cores: not claiming"; return 0; fi
    for hf in $HOLD_FILES; do [ -e "${hf/#\~/$HOME}" ] && { log "hold file $hf present: not claiming"; return 0; }; done
    if [ -n "$GATE_PGREP" ] && pgrep -f "$GATE_PGREP" >/dev/null; then log "gate running ($GATE_PGREP): not claiming"; return 0; fi
    # 2026-11-15: keep 1 Isaac slot free for L1 re-scores (orch); starved re-scores ended NOT SHOWN / INFRA FAIL
    local ns=$(ls /tmp/isaac_slot_* 2>/dev/null | wc -l); [ $ns -ge 2 ] || ns=4
    local held=$(for f in /tmp/isaac_slot_*; do [ -e $f ] && { flock -n $f true 2>/dev/null || echo x; }; done | wc -l)
    if [ $(nrun) -ge $((ns-1)) ] || [ $held -ge $((ns-1)) ]; then log "slot reserve: pool jobs $(nrun), Isaac slots held $held/$ns -> not claiming"; return 0; fi
    claim $j || { log "claim lost $j"; continue; }
    md=$R/logs/$j; gsutil cat $B/claimed/$j > $md 2>/dev/null || cp $Q/$j $md   # the exact version we claimed
    log "CLAIM $j"
    run_job $j $md >> $LOG 2>&1 9>&- & echo $! > $R/run/$j.pid   # 9>&-: jobs must not hold the runner lock
    return 0   # one claim per pass (60 s): load/GPU readings must see the new job before the next claim
  done
}

case ${1:-loop} in
  loop)
    exec 9> $R/runner2.flock; flock -n 9 || { echo "already running"; exit 0; }
    boot=$(( $(date +%s) - $(cut -d. -f1 /proc/uptime) ))
    until [ -e ~/rss/.vm_sync_ok ] && [ $(stat -c %Y ~/rss/.vm_sync_ok) -ge $boot ]; do
      [ -e $R/STOP ] && exit 0; log "waiting for vm_sync.sh (~/rss/.vm_sync_ok newer than boot)"; sleep 120; done
    requeue_own; log "loop start pid=$$ maxpar=$MAXPAR loadmax=$LOADMAX"
    while [ ! -e $R/STOP ]; do pass; sleep 60 9>&-; done
    log "STOP file seen; no new claims; waiting for $(nrun) running job(s)"; wait; log "loop exit" ;;
  once)
    exec 9> $R/runner2.flock; flock -n 9 || { echo "loop already running"; exit 1; }
    requeue_own; pass; wait; tail -5 $LOG ;;
  status) for f in $R/run/*.pid; do [ -e "$f" ] && echo "$(basename $f .pid) pid=$(cat $f)"; done; tail -5 $LOG ;;
  install)  # copy to ~/rss/pool_runner/pool_runner.sh first
    (crontab -l 2>/dev/null | grep -v pool_runner.sh; echo "@reboot sleep 30; setsid nohup bash $R/pool_runner.sh loop >> $R/nohup.log 2>&1 < /dev/null &") | crontab -
    setsid nohup bash $R/pool_runner.sh loop >> $R/nohup.log 2>&1 < /dev/null & sleep 2; pgrep -fa "[p]ool_runner.sh loop" ;;
esac
