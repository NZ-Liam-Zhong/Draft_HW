#!/bin/bash
# isaac_try_c.sh start|result   (run from the twin folder on D; 2026-11-06)
# Export THIS twin to Isaac and run the delivery gates' Isaac rest check, on machine C (exportd; 1-3 min, in the
# background). `result` prints PASS/FAIL and what moved. Same exporter and check as the delivery gates.
cmd=${1:-result}; TW=$(pwd -P); NAME=$(basename "$TW"); Q=/autodl-fs/data/rss/hosts/C/exportq
W=/autodl-fs/data/rss/hosts/C/isaac_try/$NAME; ST=$W/state
case "$NAME" in *__codex) ;; *) echo "run this from your twin folder"; exit 1;; esac
if [ "$cmd" = start ]; then
  if [ -f $ST ] && [ -e "$Q/$(cat $ST).req.json" -o -e "$Q/$(cat $ST).work.json" ]; then echo "already running; run: isaac_try_c.sh result"; exit 0; fi
  if [ ! -f $Q/heartbeat ] || [ $(( $(date +%s) - $(stat -c %Y $Q/heartbeat) )) -gt 120 ]; then echo "the Isaac service is not running now; skip this check"; exit 0; fi
  rm -rf $W; mkdir -p $W/logs; id="$NAME.try$(date +%s)"; echo $id > $ST
  python3 -c "import json,sys; open(sys.argv[1],'w').write(json.dumps({'twin':sys.argv[2],'out':sys.argv[3],'logs':sys.argv[4]}))" "$Q/$id.req.tmp" "$TW" "$W/isaac" "$W/logs" && mv "$Q/$id.req.tmp" "$Q/$id.req.json"
  echo "started: export + Isaac rest check on the Isaac machine (1-3 min). Keep working; then run: isaac_try_c.sh result"
  exit 0
fi
[ -f $ST ] || { echo "no check started: run isaac_try_c.sh start"; exit 0; }
id=$(cat $ST)
if [ -e "$Q/$id.req.json" ] || [ -e "$Q/$id.work.json" ]; then echo "still running; check again in a minute"; exit 0; fi
[ -f "$Q/$id.done.json" ] && mv "$Q/$id.done.json" $W/done.json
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
