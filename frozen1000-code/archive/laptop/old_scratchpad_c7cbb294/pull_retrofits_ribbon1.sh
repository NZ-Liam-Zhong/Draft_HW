#!/bin/bash
# ribbon1 lane (copy of pull_retrofits_mech3.sh, DONE dir only): deliver finished mechanism retrofits to the NAS (every 5 min with "loop").
#   pass + changed  -> NAS twin/ and isaac/ replaced; the delivered ones kept as twin.pre_retrofit/ isaac.pre_retrofit/
#                      (an isaac/ that was a rod re-export is kept as isaac.rods/); RETROFIT.md + retrofit.json + diff
#   pass, unchanged -> nothing replaced; RETROFIT.md says the agent found no join the task operates
#   not passing     -> nothing replaced; the attempt is kept as retrofit_failed/ for review
# usage: pull_retrofits.sh <host> <root on host> [loop]
HOST=$1; R=$2; NAS=/mnt/nas/Finished_Scenes/rss
LOG=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/pull_retrofits_gem.log
DONE=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/retrofits_delivered_ribbon1; mkdir -p $DONE
rs() { rsync -a -e "ssh -o BatchMode=yes" "$@" < /dev/null; }
pull() {
  for name in $(ssh -n -o BatchMode=yes $HOST "cd $R/results && ls -d */status.json 2>/dev/null | cut -d/ -f1" 2>/dev/null | grep -v setlocale); do
    s=${name%__codex}; s=${s%__gemini}; [ -e $DONE/$s ] && continue; [ -d $NAS/$s ] || continue
    T=$(mktemp -d /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/rtf.XXXX)
    rs $HOST:$R/results/$name/ $T/result/ && rs --exclude run $HOST:$R/robosimstudio/examples/live/twins/$name/ $T/twin/ || { rm -rf $T; continue; }
    verdict=$(python3 -I - "$T/result/status.json" <<'EOF'
import json, sys
j = json.load(open(sys.argv[1])); i = j.get("isaac") or {}; v = j.get("verdict") or {}
gates = all(i.get(k) for k in ("validation_ok", "isaac_check_ok")) and i.get("grain_check_ok") is not False
ok = gates and v.get("class") == "pass"
print("PASS" if ok and (j.get("changed_lines") or 0) > 0 else "NOCHANGE" if ok else "FAIL")
EOF
)
    # content check: the change must really add the expected mechanism (Gemini: a 'pass' with no plug, commented-out stickers)
    if [ "$verdict" = PASS ] || [ "$verdict" = NOCHANGE ]; then
      g=$(python3 -I /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/retrofit_guard.py $T/result/status.json $T/result/retrofit.diff)
      [ "$g" != OK ] && { echo "$(date +%T) $HOST $s: content check $g" >> $LOG; verdict=FAIL; }
    fi
    note() {  # $1 heading
      python3 -I - "$T/result/status.json" "$1" > $2 <<'EOF'
import json, sys
j = json.load(open(sys.argv[1])); i = j.get("isaac") or {}; v = j.get("verdict") or {}
print(f"# Mechanism retrofit: {sys.argv[2]}\n")
print(f"- Retrofit session: {j.get('started_at')} to {j.get('finished_at')} ({(j.get('agent_run') or {}).get('seconds', 0) / 60:.0f} min agent)")
print(f"- Join hint given: {(j.get('retrofit') or {}).get('mechanisms_hint', '')}")
print(f"- Gates after: validation {i.get('validation_ok')}, roundtrip (cross-check) {i.get('roundtrip_ok')}, "
      f"Isaac {i.get('isaac_check_ok')} ({v.get('tolerance')}), grain {i.get('grain_check_ok')}")
print(f"- Lines changed in scene.py + task.json: {j.get('changed_lines')}")
print("\nThe agent's own account is the '## Retrofit' section of twin/REPORT.md; the exact change is retrofit.diff.")
EOF
    }
    if [ "$verdict" = PASS ]; then
      D=$NAS/$s
      [ -e $D/twin.pre_retrofit ] || mv $D/twin $D/twin.pre_retrofit
      if [ -e $D/isaac.prev ] && [ ! -e $D/isaac.rods ]; then mv $D/isaac $D/isaac.rods
      elif [ ! -e $D/isaac.pre_retrofit ]; then mv $D/isaac $D/isaac.pre_retrofit; else rm -rf $D/isaac; fi
      [ -d $D/retrofit_failed ] && [ ! -e $D/retrofit_failed.v2 ] && mv $D/retrofit_failed $D/retrofit_failed.v2
      rm -rf $D/retrofit_failed $D/twin; cp -a $T/twin $D/twin && cp -a $T/result/isaac $D/isaac
      cp $T/result/retrofit.diff $D/retrofit.diff; cp $T/result/status.json $D/retrofit.json; note "joins added" $D/RETROFIT.md
      echo "$(date +%T) $HOST $s: DELIVERED (pass, $(python3 -c "import json;print(json.load(open('$T/result/status.json')).get('changed_lines'))") lines)" >> $LOG
    elif [ "$verdict" = NOCHANGE ]; then
      note "no change (the agent found no join the task operates)" $NAS/$s/RETROFIT.md; cp $T/result/status.json $NAS/$s/retrofit.json
      echo "$(date +%T) $HOST $s: no change needed" >> $LOG
    else
      [ -d $NAS/$s/retrofit_failed ] && [ ! -e $NAS/$s/retrofit_failed.v2 ] && mv $NAS/$s/retrofit_failed $NAS/$s/retrofit_failed.v2
      rm -rf $NAS/$s/retrofit_failed; mkdir -p $NAS/$s/retrofit_failed && cp -a $T/twin $T/result $NAS/$s/retrofit_failed/
      echo "$(date +%T) $HOST $s: FAILED -- kept as retrofit_failed/, delivered scene untouched" >> $LOG
    fi
    touch $DONE/$s; rm -rf $T
  done; }
pull; while [ "$3" = loop ]; do sleep 300; pull; done
