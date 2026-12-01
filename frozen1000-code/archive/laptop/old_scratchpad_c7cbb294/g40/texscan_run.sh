#!/bin/bash
# texscan_run.sh <ids>: pull scene.usda + texture_fix + usdz of each eval package (doability bucket copy) and scan (CPU only).
cd ~/texscan; mkdir -p pk; > scan.jsonl
while read s; do
  d=pk/$s; mkdir -p $d/original/native_package
  gsutil -q cp gs://rss-frozen1000-sync/to_gcp/doability/$s/scene.usda $d/ 2>/dev/null || { echo "{\"scene\": \"$s\", \"error\": \"no scene.usda in doability copy\"}" >> scan.jsonl; continue; }
  gsutil -q cp gs://rss-frozen1000-sync/to_gcp/doability/$s/original/native_package/scene.usdz $d/original/native_package/ 2>/dev/null
  gsutil -q -m rsync -r gs://rss-frozen1000-sync/to_gcp/doability/$s/texture_fix $d/texture_fix 2>/dev/null
  nice -n 19 ~/rss/robosimstudio/.venv/bin/python texscan.py $d/scene.usda >> scan.jsonl 2>/dev/null
done < $1
echo SCAN_DONE >> scan.jsonl
