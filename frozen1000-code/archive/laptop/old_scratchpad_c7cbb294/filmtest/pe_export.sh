#!/bin/bash
# pe_export.sh <base|patched> <sid> : export the twin copy with that exporter into patch_eval/exp/<variant>/<sid>,
# then the production isaac_check on it. Never touches production bundles.
V=$1; S=$2; E=~/rss/filmtest/patch_eval; OUT=$E/exp/$V/$S; LOG=$E/logs/$V/$S; mkdir -p $LOG; rm -rf $OUT
export CUDA_VISIBLE_DEVICES=0 OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
export PYTHONPATH=$E/pipe_$V:$HOME/rss/robosimstudio
cd ~/rss/robosimstudio
t0=$(date +%s)
timeout 1200 .venv/bin/python -m rss_isaac_export $E/twins/$S --out $OUT --settle 100 > $LOG/export.log 2>&1; ex=$?
if [ $ex -ne 0 ] && [ ! -f $OUT/validation.json ]; then
  timeout 2400 .venv/bin/python -m rss_isaac_export $E/twins/$S --out $OUT --settle 0 > $LOG/export0.log 2>&1; ex=$?
fi
t1=$(date +%s)
timeout 900 ~/rss/isaac/bin/python $E/pipe_$V/rss_isaac_export/isaac_check.py $OUT --gpu 0 > $LOG/isaac_check.log 2>&1
echo "$V $S export_exit=$ex export_s=$((t1-t0)) check_s=$(( $(date +%s)-t1 ))"
