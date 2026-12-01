#!/bin/bash
# val_batch.sh <list of labels>: lint each copied scene (built here, GPU 0), one at a time. Dev/validation only.
export CUDA_VISIBLE_DEVICES=0 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 PYTHONPATH=/autodl-fs/data/rss/shared/robosimstudio
PY=/autodl-fs/data/rss/shared/robosimstudio/.venv/bin/python; D=/autodl-fs/data/rss/hosts/C/dev/lint
mkdir -p /tmp/lintval/out
for lab in "$@"; do
  [ -f /tmp/lintval/out/$lab.json ] && continue
  t=$(date +%s)
  timeout 1500 $PY $D/lint_scene.py /tmp/lintval/scenes/$lab --build --out /tmp/lintval/out/$lab.json > /tmp/lintval/out/$lab.log 2>&1
  echo "$lab exit=$? secs=$(( $(date +%s) - t ))" >> /tmp/lintval/out/batch.log
done
echo DONE >> /tmp/lintval/out/batch.log
