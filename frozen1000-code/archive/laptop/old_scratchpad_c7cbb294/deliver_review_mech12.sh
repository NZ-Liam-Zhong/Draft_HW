#!/bin/bash
# deliver_review_mech12.sh (copy of deliver_review_mech3.sh, header text only) <scene_id> <change|nochange> "<one-line hand-review note>"
# Delivers a retrofit kept as retrofit_failed/ after hand review (guard v2 REVIEW). change: as pull_retrofits does
# for a pass (old twin/isaac kept as *.pre_retrofit, or isaac.rods); nochange: only RETROFIT.md + retrofit.json.
s=$1; kind=$2; note=$3; NAS=/mnt/nas/Finished_Scenes/rss; D=$NAS/$s; F=$D/retrofit_failed
LOG=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/pull_retrofits_gem.log
[ -d $F/result ] && [ -d $F/twin ] || { echo "no retrofit_failed/ for $s"; exit 1; }
v=$(python3 -I -c "
import json; j=json.load(open('$F/result/status.json')); i=j.get('isaac') or {}; v=j.get('verdict') or {}
ok=all(i.get(k) for k in ('validation_ok','isaac_check_ok')) and i.get('grain_check_ok') is not False and v.get('class')=='pass'
print('ok' if ok else 'gates')")
[ "$v" = ok ] || { echo "$s: gates did not pass; not delivering"; exit 1; }
hdr() { python3 -I - "$F/result/status.json" "$1" "$note" <<'EOF'
import json, sys
j = json.load(open(sys.argv[1])); i = j.get("isaac") or {}; v = j.get("verdict") or {}
print(f"# Mechanism retrofit: {sys.argv[2]} (hand-reviewed 2026-11-06)\n")
print(f"- Hand review: {sys.argv[3]}")
print(f"- Retrofit session: {j.get('started_at')} to {j.get('finished_at')} (Codex, mechanism retrofit lanes mech1/mech2)")
print(f"- Gates after: validation {i.get('validation_ok')}, roundtrip (cross-check) {i.get('roundtrip_ok')}, "
      f"Isaac {i.get('isaac_check_ok')} ({v.get('tolerance')}), grain {i.get('grain_check_ok')}")
print(f"- Lines changed in scene.py + task.json: {j.get('changed_lines')}")
print("\n## The agent's account")
EOF
}
if [ "$kind" = change ]; then
  [ -e $D/twin.pre_retrofit ] || mv $D/twin $D/twin.pre_retrofit
  if [ -e $D/isaac.prev ] && [ ! -e $D/isaac.rods ]; then mv $D/isaac $D/isaac.rods
  elif [ ! -e $D/isaac.pre_retrofit ]; then mv $D/isaac $D/isaac.pre_retrofit; else rm -rf $D/isaac; fi
  rm -rf $D/twin; cp -a $F/twin $D/twin && cp -a $F/result/isaac $D/isaac || { echo "$s: copy failed"; exit 1; }
  cp $F/result/retrofit.diff $D/retrofit.diff; cp $F/result/status.json $D/retrofit.json
  { hdr "joins added"; sed -n '/## Retrofit/,$p' $F/twin/REPORT.md | tail -n +2; } > $D/RETROFIT.md
  echo "$(date +%T) review $s: DELIVERED after hand review" >> $LOG
else
  cp $F/result/status.json $D/retrofit.json
  { hdr "no change (reviewed by hand)"; sed -n '/## Retrofit/,$p' $F/twin/REPORT.md | tail -n +2; } > $D/RETROFIT.md
  echo "$(date +%T) review $s: no change, reviewed by hand" >> $LOG
fi
rm -rf $F; echo "$s: done ($kind)"
