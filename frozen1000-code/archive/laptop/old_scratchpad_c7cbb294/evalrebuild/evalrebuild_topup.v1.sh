#!/bin/bash
# Eval soft-part rebuilds (user-approved 2026-11-06), host side, as rss: the rebuild clips go before every other clip.
# Every 30 s, while the feeder and runner are up and no drain-restart runs:
#  1. keep TARGET clips released and not started (job.json.hold -> job.json), counting this host's rebuild ids (IDS,
#     in order) plus the earlier rebuilds released before them (PRIOR, may be empty; they still go first);
#  2. while at least WORKERS rebuild clips are released and waiting, put the feeder's other released-but-unstarted
#     clips back on hold (job.json -> job.json.hold), so a free worker always takes a rebuild clip. With TARGET
#     released, the feeder (--ready 6 on D, 2 on C) releases none of its own.
# Ends when every id has started (the feeder then works as before).
#   setsid nohup bash evalrebuild_topup.sh <target> <workers> <ids file> [<prior ids file>] >> evalrebuild_topup.log 2>&1 &
TARGET=$1; WORKERS=$2; IDS=$3; PRIOR=${4:-/dev/null}
R=~/rss; SRC=$R/sources; RES=$R/results
log() { echo "$(date -u +%FT%TZ) $*"; }
started() { compgen -G "$RES/${1}__*" >/dev/null; }
log "start: target $TARGET, workers $WORKERS, $(grep -c . $IDS) ids, $(grep -c . $PRIOR) prior"
gate_was=""
while true; do
  gate=""
  pgrep -f "[d]rain_restart" >/dev/null && gate="drain-restart running"
  [ -z "$gate" ] && ! pgrep -f "[f]eeder.py --round" >/dev/null && gate="feeder down"
  [ -z "$gate" ] && ! pgrep -f "[r]unner.py --gpus" >/dev/null && gate="runner down"
  if [ -n "$gate" ]; then
    [ "$gate" != "$gate_was" ] && log "waiting: $gate"; gate_was=$gate; sleep 30; continue
  fi
  [ -n "$gate_was" ] && log "gate open"; gate_was=""
  rel=0; mine=0; left=0
  while read -r s; do [ -n "$s" ] || continue
    [ -e $SRC/$s/job.json ] && ! started $s && rel=$((rel+1)); done < "$PRIOR"
  while read -r s; do [ -n "$s" ] || continue
    started $s && continue
    left=$((left+1))
    [ -e $SRC/$s/job.json ] && { rel=$((rel+1)); mine=$((mine+1)); }; done < "$IDS"
  [ $left -eq 0 ] && { log "all ids started; done"; exit 0; }
  while read -r s; do [ -n "$s" ] || continue
    [ $rel -ge $TARGET ] && break
    if [ -e $SRC/$s/job.json.hold ] && [ ! -e $SRC/$s/job.json ] && ! started $s; then
      mv $SRC/$s/job.json.hold $SRC/$s/job.json && rel=$((rel+1)) && mine=$((mine+1)) && log "released $s"
    fi
  done < "$IDS"
  if [ $mine -ge $WORKERS ]; then
    for j in $SRC/*/job.json; do [ -e "$j" ] || continue; s=$(basename $(dirname $j))
      grep -qx "$s" "$IDS" "$PRIOR" && continue
      started $s && continue
      mv "$j" "$j.hold" && log "held back $s"
    done
  fi
  sleep 30
done
