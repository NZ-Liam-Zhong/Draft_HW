#!/bin/bash
# Eval soft-part rebuilds (user-approved 2026-11-06), host side, as rss: the rebuild clips go before every other clip.
# Every 30 s, while the feeder and runner are up and no drain-restart runs:
#  1. keep TARGET of this host's rebuild ids (IDS, in order) released and not started (job.json.hold -> job.json);
#     an id claimed elsewhere (job.json.on_E: the Claude pilot on E, 2026-11-06) is skipped;
#  2. while at least WORKERS of them are released and waiting, put every other released-but-unstarted clip back on
#     hold (job.json -> job.json.hold), so a free worker always takes a rebuild clip. With TARGET released, the feeder
#     (--ready 6 on D, 2 on C) releases none of its own.
# When every id has started: release the AFTER clips (C: the 6 earlier rebuilds held back for these, user 2026-11-06)
# and end; the feeder then works as before.
#   setsid nohup bash evalrebuild_topup.sh <target> <workers> <ids file> [<after ids file>] >> evalrebuild_topup.log 2>&1 &
TARGET=$1; WORKERS=$2; IDS=$3; AFTER=${4:-/dev/null}
R=~/rss; SRC=$R/sources; RES=$R/results
log() { echo "$(date -u +%FT%TZ) $*"; }
started() { compgen -G "$RES/${1}__*" >/dev/null; }
log "start: target $TARGET, workers $WORKERS, $(grep -c . $IDS) ids, $(grep -c . $AFTER) after"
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
    started $s && continue
    [ -e $SRC/$s/job.json.on_E ] && continue
    left=$((left+1))
    [ -e $SRC/$s/job.json ] && { rel=$((rel+1)); mine=$((mine+1)); }; done < "$IDS"
  if [ $left -eq 0 ]; then
    while read -r s; do [ -n "$s" ] || continue
      [ -e $SRC/$s/job.json.hold ] && [ ! -e $SRC/$s/job.json ] && ! started $s &&
        mv $SRC/$s/job.json.hold $SRC/$s/job.json && log "released (after) $s"
    done < "$AFTER"
    log "all ids started; done"; exit 0
  fi
  while read -r s; do [ -n "$s" ] || continue
    [ $rel -ge $TARGET ] && break
    if [ -e $SRC/$s/job.json.hold ] && [ ! -e $SRC/$s/job.json ] && [ ! -e $SRC/$s/job.json.on_E ] && ! started $s; then
      mv $SRC/$s/job.json.hold $SRC/$s/job.json && rel=$((rel+1)) && mine=$((mine+1)) && log "released $s"
    fi
  done < "$IDS"
  if [ $mine -ge $WORKERS ]; then
    for j in $SRC/*/job.json; do [ -e "$j" ] || continue; s=$(basename $(dirname $j))
      grep -qx "$s" "$IDS" && continue
      started $s && continue
      mv "$j" "$j.hold" && log "held back $s"
    done
  fi
  sleep 30
done
