#!/bin/bash
# isaac_try_c.sh start|result   (machine E version, 2026-11-10; same name as the prompt uses)
# Export THIS twin to Isaac and run the delivery gates' Isaac rest check LOCALLY on E (GPU $ISAAC_TRY_GPU, default 2),
# in the background (2-5 min). `result` prints PASS/FAIL and what moved. Same exporter and check as the delivery gates.
cmd=${1:-result}; TW=$(pwd -P); NAME=$(basename "$TW")
W=$HOME/rss/isaac_try/$NAME; ST=$W/state; R=$HOME/rss; REPO=$R/robosimstudio; PIPE=$R/rss_real2sim_pipeline
case "$NAME" in *__codex|*__claude|*__gemini) ;; *) echo "run this from your twin folder"; exit 1;; esac
if [ "$cmd" = start ]; then
  if [ -f $W/running ] && kill -0 $(cat $W/running) 2>/dev/null; then echo "already running; run: isaac_try_c.sh result"; exit 0; fi
  rm -rf $W; mkdir -p $W/logs; echo local > $ST
  ( export CUDA_VISIBLE_DEVICES=${ISAAC_TRY_GPU:-0} OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
    export PYTHONPATH=$PIPE:$REPO ROBOSIMSTUDIO_RENDERER=tiled TMPDIR=$HOME/tmp; cd $REPO
    timeout 1200 $REPO/.venv/bin/python -m rss_isaac_export "$TW" --out $W/isaac --settle 100 > $W/logs/isaac_export.log 2>&1
    echo "{\"export\": {\"exit\": $?}}" > $W/done.tmp
    timeout 900 $R/isaac/bin/python $PIPE/rss_isaac_export/isaac_check.py $W/isaac --gpu 0 > $W/logs/isaac_check.log 2>&1
    mv $W/done.tmp $W/done.json; rm -f $W/running ) > /dev/null 2>&1 < /dev/null &
  echo $! > $W/running
  echo "started: export + Isaac rest check on this machine (2-5 min). Keep working; then run: isaac_try_c.sh result"
  exit 0
fi
[ -f $ST ] || { echo "no check started: run isaac_try_c.sh start"; exit 0; }
if [ -f $W/running ] && kill -0 $(cat $W/running) 2>/dev/null; then echo "still running; check again in a minute"; exit 0; fi
python3 - "$W" <<'PY'
import json, sys
W = sys.argv[1]
try: d = json.load(open(W + "/done.json"))
except Exception: d = {}
if d.get("service_error") or (d.get("export") or {}).get("exit") not in (0, 1, None):
    log = open(W + "/logs/isaac_export.log", errors="replace").read().splitlines() if __import__("os").path.exists(W + "/logs/isaac_export.log") else []
    print("EXPORT FAILED:", d.get("service_error") or "", "\n".join([l for l in log if "Error" in l][-3:])); sys.exit()
try: c = json.load(open(W + "/isaac/isaac_check.json"))
except Exception:
    print("NO ISAAC RESULT yet (export or check failed); see", W + "/logs"); sys.exit()
v = json.load(open(W + "/isaac/validation.json")) if __import__("os").path.exists(W + "/isaac/validation.json") else {}
print("ISAAC CHECK:", "PASS" if c.get("ok") else "FAIL", "| tolerance:", c.get("tolerance"), "| finite:", c.get("finite"), "| USD validation:", v.get("ok"))
for r in (c.get("rest_failures") or [])[:8]:
    print(f"  rigid body {r['body'].split('/')[-1]} drifted {r['drift_m']*1000:.1f} mm at rest (limit is a few mm)")
for x in c.get("deformables") or []:
    if (not x.get("finite")) or (x.get("lowest_point_drop_m") or 0) > 0.02 or (x.get("max_point_motion_m") or 0) > 0.05:
        print(f"  soft object {x['prim'].split('/')[-1]}: lowest point dropped {1000*(x.get('lowest_point_drop_m') or 0):.0f} mm, max motion {1000*(x.get('max_point_motion_m') or 0):.0f} mm, finite {x.get('finite')}")
for m in c.get("mechanisms") or []:
    for e in m.get("errors") or []: print(f"  mechanism {m.get('name')}: {e}")
for e in (v.get("errors") or [])[:5]: print("  USD:", str(e)[:200])
PY
