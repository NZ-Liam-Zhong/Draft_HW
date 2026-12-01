#!/bin/bash
# pull_repairs.sh [loop]: deliver C's repairs of D's failed scenes (gem_rep lane, 2026-11-06), every 5 min with "loop".
#   passes the gates -> NAS twin/ and isaac/ replaced (D's kept as twin.pre_repair/ isaac.pre_repair/), REPAIR.md,
#                       status.json replaced (D's kept as status.d.json) and the scene re-queued for the audit
#   still failing    -> nothing changed on the NAS; logged
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; NAS=/mnt/nas/Finished_Scenes/rss
LOG=$S/pull_repairs.log; DONE=$S/repairs_done; mkdir -p $DONE; H=rss-c
RES=/autodl-fs/data/rss/hosts/C/rep/results; TW=/opt/rss/r2/robosimstudio/examples/live/twins
rs() { rsync -az -e "ssh -o BatchMode=yes" "$@" < /dev/null; }
pull() {
  for g in $(ssh -n -o BatchMode=yes $H "cd $RES && for d in */; do python3 -c \"import json,sys;s=json.load(open('\${d}status.json'));sys.exit(0 if s.get('attempts') else 1)\" 2>/dev/null && echo \${d%/}; done" 2>/dev/null | grep -v setlocale); do
    s=${g%__gemini}; [ -e $DONE/$s ] && continue; D=$NAS/$s
    T=$(mktemp -d $S/rep/pull.XXXX)
    rs $H:$RES/$g/ $T/result/ && rs --exclude run --exclude ref/clip.mp4 --exclude '*.sock' --exclude '*.pid' --exclude __pycache__ $H:$TW/$g/ $T/twin/ || { rm -rf $T; continue; }
    v=$(python3 -I - "$T/result/status.json" <<'PY'
import json, sys
s = json.load(open(sys.argv[1])); i = s.get("isaac") or {}
ok = i.get("validation_ok") and i.get("isaac_check_ok") and i.get("grain_check_ok") is not False
k = s.get("kept_attempt"); a = (s.get("attempts") or [])
modes = "+".join(x.get("mode", "?") for x in a)
print(("PASS" if ok else "FAIL") + f" kept={k} ladder={modes}")
PY
)
    if [[ "$v" == PASS* ]] && [ -f $T/result/isaac/scene.usda ] && [ -f $T/twin/task.json ]; then
      mkdir -p $D
      [ -d $D/twin ] && [ ! -e $D/twin.pre_repair ] && mv $D/twin $D/twin.pre_repair
      [ -d $D/isaac ] && [ ! -e $D/isaac.pre_repair ] && mv $D/isaac $D/isaac.pre_repair
      [ -f $D/status.json ] && [ ! -e $D/status.d.json ] && cp $D/status.json $D/status.d.json
      rm -rf $D/twin $D/isaac; cp -a $T/twin $D/twin && cp -a $T/result/isaac $D/isaac && cp $T/result/status.json $D/status.json
      printf "# Repaired on C (2026-11-06)\n\nD's build failed its Isaac gate; C's repair lane (Gemini, D's production repair/rebuild prompts, today's exporter) re-ran the retry ladder: %s.\nD's version is kept as twin.pre_repair/ and isaac.pre_repair/ (status.d.json).\n" "$v" > $D/REPAIR.md
      grep -v "^$s\$" $S/audit_seen.txt > $S/audit_seen.tmp && mv $S/audit_seen.tmp $S/audit_seen.txt
      echo "$(date +%T) $s: REPAIRED and delivered ($v)" >> $LOG
    else
      echo "$(date +%T) $s: still failing after C's ladder ($v); NAS unchanged" >> $LOG
    fi
    touch $DONE/$s; rm -rf $T
  done; }
pull; while [ "$1" = loop ]; do sleep 300; pull; done
