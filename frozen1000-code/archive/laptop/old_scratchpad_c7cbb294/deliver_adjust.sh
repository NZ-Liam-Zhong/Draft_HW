#!/bin/bash
# deliver_adjust.sh <scene_id> "<hand-review note>"
# Deliver a hand-reviewed cloth adjustment kept as adjust_attempt/: export replaced (old kept as isaac.pre_softfix),
# twin replaced if changed (old kept as twin.pre_adjust), SOFTFIX.md written, CLOTH_NOTE.md removed.
s=$1; note=$2; NAS=/mnt/nas/Finished_Scenes/rss; D=$NAS/$s; F=$D/adjust_attempt
LOG=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/pull_retrofits_gem.log
[ -d $F/result/isaac ] && [ -f $F/result/isaac/scene.usda ] || { echo "$s: no adjust_attempt yet"; exit 1; }
ok=$(python3 -c "import json;i=json.load(open('$F/result/status.json')).get('isaac') or {};print(bool(i.get('validation_ok') and i.get('isaac_check_ok')))")
[ "$ok" = True ] || { echo "$s: attempt does not pass Isaac"; exit 1; }
ch=$(python3 -c "import json;print(json.load(open('$F/result/status.json')).get('changed_lines') or 0)")
[ -e $D/isaac.pre_softfix ] || mv $D/isaac $D/isaac.pre_softfix
rm -rf $D/isaac; cp -a $F/result/isaac $D/isaac
if [ "$ch" != 0 ]; then
  [ -e $D/twin.pre_adjust ] || mv $D/twin $D/twin.pre_adjust
  rm -rf $D/twin; cp -a $F/twin $D/twin; cp $F/result/retrofit.diff $D/adjust.diff
  msg="A small change to scene.py ($ch lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) makes it pass Isaac. Previous twin: twin.pre_adjust/."
else
  msg="It passes Isaac without a scene change."
fi
printf "# Soft objects fixed (2026-11-05, hand-reviewed)\n\nRe-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). %s\nHand review: %s\nPrevious export: isaac.pre_softfix/.\n" "$msg" "$note" > $D/isaac/SOFTFIX.md
rm -f $D/CLOTH_NOTE.md $D/SOFT_MOTION_NOTE.md; rm -rf $F
echo "$(date +%T) adjust $s: DELIVERED after hand review ($ch lines)" | tee -a $LOG
