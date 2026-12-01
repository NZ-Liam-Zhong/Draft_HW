#!/bin/bash
# rerun10 guard (host side, as rss): while any of our main-runner re-runs (e_ids.txt) is released and not started,
# hold every other released-but-unstarted clip (as evalrebuild_topup.sh does), so a free worker takes ours first.
# When all have started (or after 10 h): restore evalrebuild_ids.txt from the backup, ours moved to the front, and end.
#   setsid nohup bash guard.sh <dir> >> <dir>/guard.log 2>&1 &
W=$1; WAIT=$W/e_ids.txt; [ -s $W/wait_ids.txt ] && WAIT=$W/wait_ids.txt; R=~/rss; SRC=$R/sources; RES=$R/results; IDS=$R/runner/evalrebuild_ids.txt; BAK=$(cat $W/ids_backup.txt)
log() { echo "$(date -u +%FT%TZ) $*"; }
started() { compgen -G "$RES/${1}__*" >/dev/null; }
keep=" $(cat $W/e_ids.txt $W/codex_ids.txt $W/keep_ids.txt | tr '\n' ' ') "
t0=$(date +%s); declare -A seen held
log "guard start: waits for $(grep -c . $WAIT) ids, backup $BAK"
restore() {
  { cat $W/e_ids.txt $W/codex_ids.txt; grep -vxF -f <(cat $W/e_ids.txt $W/codex_ids.txt) $BAK; } > $IDS.tmp && mv $IDS.tmp $IDS
  log "IDS restored ($(grep -c . $IDS) ids, ours first): $1"; exit 0; }
while true; do
  if pgrep -f "[d]rain_restart" >/dev/null; then sleep 10; continue; fi
  waiting=0
  for s in $(cat $WAIT); do started $s && { [ -z "${seen[$s]}" ] && seen[$s]=1 && log "started $s"; continue; }
    [ -e $SRC/$s/job.json ] && waiting=$((waiting+1)); done
  left=0; for s in $(cat $WAIT); do started $s || left=$((left+1)); done
  [ $left -eq 0 ] && restore "all started"
  [ $(( $(date +%s) - t0 )) -gt 36000 ] && restore "10 h timeout, $left not started"
  if [ $waiting -gt 0 ]; then
    for j in $SRC/*/job.json; do [ -e "$j" ] || continue; s=$(basename $(dirname $j))
      case "$keep" in *" $s "*) continue;; esac
      started $s && continue
      mv -n "$j" "$j.hold" && { h=$(( ${held[$s]:-0} + 1 )); held[$s]=$h; [ $h -eq 1 ] || [ $((h % 50)) -eq 0 ] && log "held back $s (x$h)"; }
    done
  fi
  sleep 2
done
