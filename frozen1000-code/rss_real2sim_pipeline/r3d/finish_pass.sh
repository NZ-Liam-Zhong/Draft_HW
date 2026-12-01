#!/bin/bash
# After the main conversion: one retry pass (done clips are skipped), then remove stale partials.
cd /home/test/rss_real2sim_pipeline/r3d
N="/run/user/1001/gvfs/smb-share:server=10.0.0.47,share=data"
OUT="$N/Finished_Scenes/rss/_sources/caryx"
while kill -0 "$(cat convert_all.pid)" 2>/dev/null; do sleep 60; done
.venv/bin/python -I convert_r3d.py --manifest "$N/00_READY/single_arm_workflows-2026-10-13/manifest.csv" \
  --nas-root "$N" --out-root "$OUT" --scratch "$PWD/_work" --workers 3 --only caryx_todo.txt > convert_retry.log 2>&1
for d in "$OUT"/*.partial; do [ -e "$d" ] && rm -rf "$d"; done
rm -rf _work/*
ok=$(ls "$OUT" | grep -v -E 'partial|ledger' | while read c; do [ -f "$OUT/$c/source_info.json" ] && echo; done | wc -l)
echo "$(date -Is) complete folders: $ok / $(wc -l < caryx_todo.txt)" >> convert_retry.log
