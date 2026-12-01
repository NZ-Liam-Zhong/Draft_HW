#!/bin/bash
# soft_run.sh <scene> <gpu> <root>: export with the cloth/soft fix (F1 + renderer subdivision 1) and run the gates
S=$1; GPU=${2:-0}; D=$3; TW=$D/$S/twin; OUT=$D/$S/isaac; LOG=$D/$S/logs; mkdir -p $LOG
PY=~/rss/robosimstudio/.venv/bin/python; IPY=~/rss/isaac/bin/python
export CUDA_VISIBLE_DEVICES=$GPU OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 TMPDIR=${TMPDIR:-/tmp}
unset ROBOSIMSTUDIO_DEVICE; export PYTHONPATH=$D/code
cd ~/rss/robosimstudio; rm -rf $OUT
timeout 2400 $PY -m rss_isaac_export $TW --out $OUT --settle 100 --cloth-render subdiv --cloth-render-levels 1 > $LOG/export.log 2>&1; echo "export exit $?"
timeout 2400 $PY -m rss_isaac_export.roundtrip $OUT > $LOG/roundtrip.log 2>&1; echo "roundtrip exit $?"
timeout 900 $IPY $D/code/rss_isaac_export/isaac_check.py $OUT --gpu 0 > $LOG/isaac_check.log 2>&1; echo "isaac_check exit $?"
timeout 900 $IPY $D/code/rss_isaac_export/grain_check.py $OUT --gpu 0 > $LOG/grain_check.log 2>&1; echo "grain_check exit $?"
