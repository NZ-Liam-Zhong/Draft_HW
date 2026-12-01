#!/bin/bash
# isaac_try.sh start|result  (run from the twin folder)
# Export this twin to Isaac with the soft-object fix (the same exporter and settings as the delivery gates) and run
# the Isaac rest check, in the background (5-10 min). `result` prints the summary once it is done.
cmd=${1:-result}; TW=$(pwd); NAME=$(basename "$TW"); W=/home/rss/tmp/isaac_try/$NAME; mkdir -p "$W"
if [ "$cmd" = start ]; then
  if [ -f "$W/running" ] && kill -0 "$(cat $W/running)" 2>/dev/null; then echo "already running (started $(stat -c %y $W/running | cut -c12-19)); run: isaac_try.sh result"; exit 0; fi
  rm -rf "$W/isaac" "$W/summary.txt" "$W/log.txt"
  (
    export OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 TMPDIR=/home/rss/tmp
    export PYTHONPATH=/opt/rss/r2adj/rss_real2sim_pipeline CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0}
    unset ROBOSIMSTUDIO_DEVICE; cd /home/rss/tmp
    timeout 1500 /opt/rss/r2/robosimstudio/.venv/bin/python -m rss_isaac_export "$TW" --out "$W/isaac" --settle 100 \
      --cloth-render subdiv --cloth-render-levels 1 > "$W/log.txt" 2>&1 || echo "EXPORT FAILED (exit $?)" >> "$W/log.txt"
    if [ -f "$W/isaac/scene.usda" ]; then
      timeout 900 /root/autodl-tmp/isaac/bin/python /opt/rss/r2adj/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py \
        "$W/isaac" --gpu 0 >> "$W/log.txt" 2>&1
    fi
    python3 - "$W" > "$W/summary.txt" 2>&1 <<'EOF'
import json, sys
W = sys.argv[1]
try:
    c = json.load(open(W + "/isaac/isaac_check.json"))
except Exception:
    log = open(W + "/log.txt", errors="replace").read().splitlines()
    err = [l for l in log if "Error" in l or "FAILED" in l][-3:]
    print("NO ISAAC RESULT (the export or the check failed):"); print("\n".join(err) or "\n".join(log[-5:])); sys.exit()
print("ISAAC CHECK:", "PASS" if c.get("ok") else "FAIL", "| tolerance:", c.get("tolerance"), "| finite:", c.get("finite"))
for r in (c.get("rest_failures") or [])[:8]:
    print(f"  rigid body {r['body'].split('/')[-1]} drifted {r['drift_m']*1000:.1f} mm at rest (bar is a few mm)")
for d in c.get("deformables") or []:
    if (not d.get("finite")) or (d.get("lowest_point_drop_m") or 0) > 0.02 or (d.get("max_point_motion_m") or 0) > 0.05:
        print(f"  soft object {d['prim'].split('/')[-1]}: lowest point dropped {d.get('lowest_point_drop_m',0)*1000:.0f} mm, "
              f"max point motion {d.get('max_point_motion_m',0)*1000:.0f} mm, finite {d.get('finite')}")
for m in c.get("mechanisms") or []:
    for e in m.get("errors") or []: print(f"  mechanism {m.get('name')}: {e}")
EOF
    rm -f "$W/running"
  ) > /dev/null 2>&1 &
  echo $! > "$W/running"; echo "started: export + Isaac check in the background (5-10 min). Then run: isaac_try.sh result"
else
  if [ -f "$W/running" ] && kill -0 "$(cat $W/running)" 2>/dev/null; then echo "still running (started $(stat -c %y $W/running | cut -c12-19)); check again in a minute or two"; exit 0; fi
  [ -f "$W/summary.txt" ] && cat "$W/summary.txt" || echo "no result yet: run isaac_try.sh start first"
fi
