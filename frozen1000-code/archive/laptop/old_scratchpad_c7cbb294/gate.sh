#!/bin/bash
# Stage-1 gates on the GPU host, all under ~/rss/dev/stage1, one at a time.
set -u
D=$HOME/rss/dev/stage1
GPU=${GPU:-1}
export CUDA_VISIBLE_DEVICES=$GPU OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
unset ROBOSIMSTUDIO_DEVICE
export PYTHONPATH=$D/robosimstudio:$D
PY=$HOME/rss/robosimstudio/.venv/bin/python
IPY=$HOME/rss/isaac/bin/python
mkdir -p $D/logs
cd $D/robosimstudio
$PY -c "import robosimstudio;print(robosimstudio.__file__)" > $D/logs/which.txt 2>&1
for S in ${SCENES:-test_scene test_scene_world}; do
  OUT=$D/out/$S; rm -rf $OUT
  $PY -m rss_isaac_export $D/$S --out $OUT --settle 100 > $D/logs/$S.export.log 2>&1; echo "$S export $?" >> $D/logs/summary.txt
  $PY -m rss_isaac_export.roundtrip $OUT > $D/logs/$S.roundtrip.log 2>&1; echo "$S roundtrip $?" >> $D/logs/summary.txt
  $IPY $D/rss_isaac_export/isaac_check.py $OUT --gpu 0 > $D/logs/$S.isaac_check.log 2>&1; echo "$S isaac_check $?" >> $D/logs/summary.txt
done
echo DONE >> $D/logs/summary.txt
