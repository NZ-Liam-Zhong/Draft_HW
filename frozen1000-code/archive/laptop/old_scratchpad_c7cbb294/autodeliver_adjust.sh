#!/bin/bash
# Standing approval (user, 2026-11-06): soft-motion adjustments (NAS <scene>/adjust_attempt/) are delivered without hand
# review when softfix_guard.py says DELIVER (strict or relaxed pass under the soft-motion rule, no objects removed, no stiffness
# reduced); a HOLD is logged once and left for review. Loops every 5 min.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; NASR=/mnt/nas/Finished_Scenes/rss
LOG=$S/autodeliver.log; HELD=$S/autodeliver_adjust_held.txt; touch $HELD
while true; do
  for f in $(ls -d $NASR/*/adjust_attempt 2>/dev/null); do
    d=$(dirname $f); s=$(basename $d)
    grep -qx "$s" $HELD && continue
    g=$(python3 -I $S/softfix_guard.py $d)
    case "$g" in
      DELIVER) echo "$(date +%T) adjust $s: guard OK, delivering" >> $LOG
               bash $S/deliver_adjust.sh "$s" "Soft-motion fix (2026-11-06), delivered automatically: its soft pieces moved more than the new 100 mm limit in Isaac; the agent raised the soft-contact distance and re-spaced the layers (see the diff). Automatic guard: passes Isaac under the new rule (strict or relaxed tolerance; see isaac/isaac_check.json), no objects removed, no stiffness reduced." >> $LOG 2>&1 ;;
      HOLD*)   echo "$(date +%T) adjust $s: $g (left for review)" >> $LOG; echo $s >> $HELD ;;
    esac
  done
  sleep 300
done
