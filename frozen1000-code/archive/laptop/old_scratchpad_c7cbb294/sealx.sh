#!/bin/bash
# sealx.sh <variant> <mass> <iters>: export both closed-seal scenes with the dev exporter and run the Isaac check
V=$1; export RSS_SEAL_STRIP_MASS=$2 RSS_SEAL_STRIP_ITERS=$3
export CUDA_VISIBLE_DEVICES=2 OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 PYTHONPATH=/home/rss/dev/sealcode TMPDIR=/home/rss/tmp
unset ROBOSIMSTUDIO_DEVICE
cd /opt/rss/r2/robosimstudio
for d in /home/rss/dev/sealx/*/; do
  OUT=$d/isaac_$V; rm -rf $OUT
  timeout 2400 .venv/bin/python -m rss_isaac_export $d/twin --out $OUT --settle 100 --cloth-render subdiv --cloth-render-levels 1 > $d/export_$V.log 2>&1; e=$?
  timeout 900 /home/rss/rss/isaac/bin/python /home/rss/dev/sealcode/rss_isaac_export/isaac_check.py $OUT --gpu 0 > $d/check_$V.log 2>&1
  python3 -c "
import json,sys
c=json.load(open('$OUT/isaac_check.json')); m=[(x['name'],round(x.get('rest_relative_motion_m') or 0,5),x['errors'][:1]) for x in c.get('mechanisms',[]) if x.get('type')=='seal' and x.get('initial_state')=='closed']
print('$V', '$(basename $d)'[:30], 'export', $e, 'ok', c.get('ok'), c.get('tolerance'), 'over', c.get('n_bodies_over_rest_tol'), 'closed seals:', m[:6])" 2>&1 | tail -2
done
