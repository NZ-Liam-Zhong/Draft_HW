#!/bin/bash
# rerun10 setup (host side, as rss; user-approved 2026-11-07): re-run flagged eval rebuilds with the corrected brief.
#   setup.sh <dir with e_ids.txt codex_ids.txt keep_ids.txt briefs/>
# 1. brief: previous_attempts.md <- corrected brief + rejection note (old kept as .bak_softall / .bak_prererun10)
# 2. old D/C result, twin, attempts, logs of the earlier build -> ~/rss/results_rerun_old/<name>.<ts>/ (never deleted)
# 3. evalrebuild_ids.txt (read by evalrebuild_topup.sh every 30 s) -> curated: ours + keep + placeholder, so the topup
#    keeps exactly these released and holds every other unstarted clip; rerun10_guard.sh restores the full list later
# 4. release: job.json.on_E -> job.json (E's own copies stay paused); hold every other released-unstarted clip now
set -u
W=$1; TS=$(date -u +%Y%m%dT%H%M%SZ); R=~/rss; SRC=$R/sources; RES=$R/results; OLD=$R/results_rerun_old
TW=$R/robosimstudio/examples/live/twins; IDS=$R/runner/evalrebuild_ids.txt
log() { echo "$(date -u +%FT%TZ) $*"; }
started() { compgen -G "$RES/${1}__*" >/dev/null; }
mkdir -p $OLD
OURS=$(cat $W/e_ids.txt $W/codex_ids.txt)
for s in $OURS; do
  d=$SRC/$s; [ -d $d ] || { log "MISSING source $s"; continue; }
  n=${s}__codex
  # a page still serving this twin means a job runs: do not touch it
  if pgrep -af "[s]erve --port" | grep -q "twins/$n"; then log "SKIP $s: a page serves its twin"; continue; fi
  if [ -e $d/previous_attempts.md.bak_softall ]; then cp -p $d/previous_attempts.md $d/previous_attempts.md.bak_prererun10
  else cp -p $d/previous_attempts.md $d/previous_attempts.md.bak_softall; fi
  cp $W/briefs/$s.md $d/previous_attempts.md && log "brief $s ($(wc -c < $d/previous_attempts.md) chars)"
  dst=$OLD/$n.$TS; moved=""
  for pair in "$RES/$n:results" "$TW/$n:twin" "$R/attempts/$n:attempts" "$R/runner/logs/$n:logs"; do
    p=${pair%:*}; k=${pair##*:}
    [ -e $p ] || continue; mkdir -p $dst; mv $p $dst/$k && moved="$moved $k"
  done
  [ -n "$moved" ] && log "moved old$moved of $n -> $dst" || log "no old build of $n on this host"
done
cp -p $IDS $IDS.bak_rerun10_$TS && log "IDS backup $IDS.bak_rerun10_$TS"
echo $IDS.bak_rerun10_$TS > $W/ids_backup.txt
{ cat $W/e_ids.txt $W/codex_ids.txt $W/keep_ids.txt; echo rerun10_placeholder_never_built; } > $IDS.tmp && mv $IDS.tmp $IDS
log "IDS curated: $(grep -c . $IDS) lines"
for s in $(cat $W/e_ids.txt); do
  d=$SRC/$s
  if [ -e $d/job.json ]; then log "already released $s"
  elif [ -e $d/job.json.on_E ]; then mv -n $d/job.json.on_E $d/job.json && log "released $s (was on_E)"
  elif [ -e $d/job.json.hold ]; then mv -n $d/job.json.hold $d/job.json && log "released $s (was hold)"
  elif [ -e $d/job.json.done ]; then mv -n $d/job.json.done $d/job.json && log "released $s (was done)"
  else log "NO job file for $s"; fi
done
for s in $(cat $W/codex_ids.txt); do [ -e $SRC/$s/job.json ] && log "released (side runner) $s" || log "NO job.json for $s"; done
keep=" $(cat $W/e_ids.txt $W/codex_ids.txt $W/keep_ids.txt | tr '\n' ' ') "
for j in $SRC/*/job.json; do [ -e "$j" ] || continue; s=$(basename $(dirname $j))
  case "$keep" in *" $s "*) continue;; esac
  started $s && continue
  mv -n "$j" "$j.hold" && log "held back $s"
done
log "setup done"
