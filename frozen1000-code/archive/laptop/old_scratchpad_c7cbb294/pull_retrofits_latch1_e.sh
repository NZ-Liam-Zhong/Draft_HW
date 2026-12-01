#!/bin/bash
# latch1 lane (2026-11-06, user-approved): deliver finished rss.latch retrofits to the NAS (every 5 min with "loop").
# Copy of pull_retrofits_ribbon1.sh with the latch rules:
#   DELIVER only when: Isaac gates pass (validation, isaac_check strict or relaxed, grain not failed, verdict pass),
#     lines changed, retrofit_guard.py says OK (with the retrofitted task.json), and the Isaac latch test on E (GPU 2)
#     (tools/isaac_latch_lane_test.py: every latch toggles initial -> other -> initial in PhysX) passes.
#     NAS: the delivered twin/ isaac/ are kept -- as twin.pre_retrofit/ isaac.pre_retrofit/, or as twin.pre_latch/
#     isaac.pre_latch/ when an earlier retrofit already holds the .pre_retrofit names; nothing is deleted.
#     Written beside them: LATCH_RETROFIT.md, latch_retrofit.json, latch_retrofit.diff (an earlier retrofit's
#     RETROFIT.md / retrofit.json / retrofit.diff stay as they are).
#   anything else -> nothing replaced; the attempt goes to retrofit_failed/ (an earlier retrofit_failed/ is kept as
#     retrofit_failed.pre_latch/) with REASON.txt.
# Every scene gets one line in latch_lane_digest.txt. After pulling, the scene's lane copies on E are removed
# (cleanup.sh: sources, live twin, bundle, orig) for the shared disk's file quota.
# E version (2026-11-07): the lane continues on machine E (rss-e-u) with the Claude agent (claude-sonnet-5-5), results
# <id>__claude. Same delivery rules, digest and done-markers as on C. Each round also writes latch_lane/e_cost.txt from
# status.json claude_usage; past $COST_CAP (default 60 USD) it stops the E lane runner (stop.sh) and the E push loop
# (latch_lane/e/STOP), keeps delivering what has finished, and says so in the digest.
# usage: pull_retrofits_latch1_e.sh [loop]
HOST=rss-e-u; R=/home/rss/latch1; NAS=/mnt/nas/Finished_Scenes/rss
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
LOG=$S/pull_latch1_e.log; DIG=$S/latch_lane_digest.txt
DONE=$S/retrofits_delivered_latch1; mkdir -p $DONE
rs() { rsync -a -e "ssh -o BatchMode=yes" "$@" < /dev/null; }
digest() { echo "$(date '+%F %T') $1 $2" >> $DIG; }
pull() {
  for name in $(ssh -n -o BatchMode=yes $HOST "cd $R/results && ls -d */status.json 2>/dev/null | cut -d/ -f1" 2>/dev/null | grep -v setlocale); do
    s=${name%__claude}; [ -e $DONE/$s ] && continue
    [ -d $NAS/$s/twin ] || { digest $s "SKIPPED: no delivered twin on the NAS"; touch $DONE/$s; continue; }
    T=$(mktemp -d $S/rtl.XXXX)
    rs $HOST:$R/results/$name/ $T/result/ && rs --exclude run --exclude __pycache__ $HOST:$R/robosimstudio/examples/live/twins/$name/ $T/twin/ \
      || { echo "$(date +%T) $s: pull failed, retry next round" >> $LOG; rm -rf -- "$T"; continue; }
    reason=$(python3 -I - "$T/result/status.json" <<'EOF'
import json, sys
j = json.load(open(sys.argv[1])); i = j.get("isaac") or {}; v = j.get("verdict") or {}
why = []
if not i.get("validation_ok"): why.append(f"validation {i.get('validation_ok')}")
if not i.get("isaac_check_ok"): why.append(f"isaac_check {i.get('isaac_check_ok')}")
if i.get("grain_check_ok") is False: why.append("grain_check failed")
if v.get("class") != "pass": why.append(f"verdict {v.get('class')}: {(v.get('why') or '')[:160]}")
if not (j.get("changed_lines") or 0): why.append("no change (agent: see REPORT.md)")
if not why and (j.get("agent_run") or {}).get("timed_out"): pass  # a pass at the cap is still a pass
print("; ".join(why) or "OK")
EOF
)
    if [ "$reason" = OK ]; then
      g=$(python3 -I $S/retrofit_guard.py $T/result/status.json $T/result/retrofit.diff $T/twin/task.json)
      [ "$g" != OK ] && reason="content guard $g"
    fi
    lt=""
    if [ "$reason" = OK ]; then
      lt=$(ssh -n -o BatchMode=yes $HOST "bash $R/latch_test.sh $name" 2>/dev/null | grep -v setlocale | tail -1)
      rs $HOST:$R/results/$name/isaac/isaac_latch_test.json $T/result/isaac/ ; rs $HOST:$R/results/$name/isaac_latch_test.log $T/result/
      [ "$lt" != LATCH_OK ] && reason="Isaac latch test ${lt:-did not run}"
    fi
    tol=$(python3 -I -c "import json,sys; print((json.load(open(sys.argv[1])).get('verdict') or {}).get('tolerance'))" $T/result/status.json 2>/dev/null)
    note() {
      python3 -I - "$T/result/status.json" "$T/result/isaac/isaac_latch_test.json" > $1 <<'EOF'
import json, sys
j = json.load(open(sys.argv[1])); i = j.get("isaac") or {}; v = j.get("verdict") or {}
try: lt = json.load(open(sys.argv[2]))
except Exception: lt = {}
print("# Latch retrofit (printer electronic state, rss.latch), 2026-11-06\n")
print(f"- Retrofit session: {j.get('started_at')} to {j.get('finished_at')} ({(j.get('agent_run') or {}).get('seconds', 0) / 60:.0f} min agent)")
print(f"- Gates after: validation {i.get('validation_ok')}, roundtrip (cross-check) {i.get('roundtrip_ok')}, "
      f"Isaac {i.get('isaac_check_ok')} ({v.get('tolerance')}), grain {i.get('grain_check_ok')}")
print(f"- Isaac latch test (each latch's key pushed in PhysX twice): all_ok {lt.get('all_ok')}")
for k, r in (lt.get("results") or {}).items():
    if k.endswith(":cycle"): print(f"  - {k[:-6]}: {' -> '.join(r.get('cycle') or [])}")
print(f"- Lines changed in scene.py + task.json: {j.get('changed_lines')}")
print("\nThe agent's own account is the '## Retrofit' section of twin/REPORT.md; the exact change is latch_retrofit.diff. "
      "The twin delivered before this pass is twin.pre_retrofit/ (or twin.pre_latch/ when an earlier retrofit holds that name).")
EOF
    }
    D=$NAS/$s
    if [ "$reason" = OK ]; then
      if [ ! -e $D/twin.pre_retrofit ] && [ ! -e $D/isaac.pre_retrofit ]; then tw=twin.pre_retrofit; is=isaac.pre_retrofit
      else tw=twin.pre_latch; is=isaac.pre_latch; fi
      if [ -e $D/$tw ] || [ -e $D/$is ]; then
        reason="not delivered: $D/$tw or $is already exists (hand check)"
      else
        mv $D/twin $D/$tw && { [ -e $D/isaac ] && mv $D/isaac $D/$is; true; } \
          && cp -a $T/twin $D/twin && cp -a $T/result/isaac $D/isaac \
          && cp $T/result/retrofit.diff $D/latch_retrofit.diff && cp $T/result/status.json $D/latch_retrofit.json \
          && note $D/LATCH_RETROFIT.md || reason="NAS copy failed (check $D by hand)"
        if [ "$reason" = OK ]; then
          w=""; grep -q "## Known limitation: printer screen and electronics" $D/twin/REPORT.md 2>/dev/null && w=" (WARN: REPORT.md still has the old 'Known limitation: printer screen' section)"
          # the agent's own RSS self-test (advisory, not a delivery gate): name any check that did not pass
          st=$(ssh -n -o BatchMode=yes $HOST "cat $R/robosimstudio/examples/live/twins/$name/run/latch_test/*/latch_test.json 2>/dev/null" 2>/dev/null | python3 -I -c "
import json, sys
try: j = json.loads(sys.stdin.read()); bad = [k for k, v in j['results'].items() if not v.get('ok')]; print('all PASS' if not bad else 'FAILED ' + ','.join(bad))
except Exception: print('not found')")
          [ "$st" != "all PASS" ] && w="$w (WARN: agent's RSS latch self-test: $st)"
          digest $s "DELIVERED [E claude-sonnet] (Isaac $tol, guard OK, latch toggles in Isaac; old kept as $tw/ $is/)$w"
          echo "$(date +%T) $s: DELIVERED" >> $LOG
        fi
      fi
    fi
    if [ "$reason" != OK ]; then
      if [ -d $D/retrofit_failed ]; then
        if [ ! -e $D/retrofit_failed.pre_latch ]; then mv $D/retrofit_failed $D/retrofit_failed.pre_latch
        else mv $D/retrofit_failed $D/retrofit_failed.latch_$(date +%s); fi
      fi
      mkdir -p $D/retrofit_failed && cp -a $T/twin $T/result $D/retrofit_failed/ && echo "latch lane 2026-11-06: $reason" > $D/retrofit_failed/REASON.txt
      digest $s "FAILED [E claude-sonnet]: $reason -- kept as retrofit_failed/, delivered scene untouched"
      echo "$(date +%T) $s: FAILED $reason" >> $LOG
    fi
    touch $DONE/$s; rm -rf -- "$T"
    ssh -n -o BatchMode=yes $HOST "bash $R/cleanup.sh $s" 2>/dev/null | grep -v setlocale >> $LOG
  done; }
COST=$S/latch_lane/e_cost.txt; CAP=${COST_CAP:-60}
cost() {
  ssh -n -o BatchMode=yes $HOST "cd $R/results 2>/dev/null && for f in */status.json; do [ -f \$f ] && echo \"== \$f\" && cat \$f; done" 2>/dev/null | python3 -I -c "
import json, sys
blocks = sys.stdin.read().split('== ')[1:]
tot = 0.0; rows = []
for b in blocks:
    name, _, body = b.partition('\n')
    try: j = json.loads(body)
    except ValueError: continue
    u = j.get('claude_usage') or {}; c = float(u.get('cost_usd') or 0); tot += c
    rows.append(f\"{name.split('/')[0]:62s} {c:7.3f} USD  sessions {u.get('sessions')} api_calls {u.get('api_calls')} model {u.get('model')} {j.get('finished_at')}\")
print(f'# latch1 lane on E (claude-sonnet-5-5) cost from status.json claude_usage; cap {sys.argv[1]} USD')
print(f'TOTAL {tot:.3f} USD over {len(rows)} finished scenes (running scenes not counted yet)')
print('\n'.join(rows))
" $CAP > $COST.tmp && mv $COST.tmp $COST
  t=$(awk '/^TOTAL/{print $2}' $COST)
  if [ -n "$t" ] && python3 -c "import sys; sys.exit(0 if float(sys.argv[1]) > float(sys.argv[2]) else 1)" $t $CAP && [ ! -e $S/latch_lane/e/STOP ]; then
    touch $S/latch_lane/e/STOP
    ssh -n -o BatchMode=yes $HOST "bash $R/stop.sh" 2>&1 | grep -v setlocale >> $LOG
    echo "$(date '+%F %T') E lane STOPPED: cost $t USD passed the cap $CAP USD (runner stopped, push stopped)" >> $DIG
  fi; }
pull; cost; while [ "$1" = loop ]; do sleep 300; pull; cost; done
