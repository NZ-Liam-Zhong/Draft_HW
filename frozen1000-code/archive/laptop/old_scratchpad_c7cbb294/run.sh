#!/bin/bash
# usage: run.sh <variant> <gpu> [export args...]   -- export + validate + roundtrip + isaac_check + grain_check
V=$1; GPU=$2; shift 2
D=/opt/rss/cloth
TW=$D/scene/twin; OUT=$D/out/$V/isaac; LOG=$D/out/$V/logs
mkdir -p $LOG
PY=/root/rss/robosimstudio/.venv/bin/python
IPY=/root/rss/isaac/bin/python
export CUDA_VISIBLE_DEVICES=$GPU OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
unset ROBOSIMSTUDIO_DEVICE
export PYTHONPATH=$D/code
cd /root/rss/robosimstudio
if [ "$SKIP_EXPORT" != 1 ]; then
  rm -rf $OUT
  T0=$SECONDS
  timeout 2400 $PY -m rss_isaac_export $TW --out $OUT --settle 100 "$@" > $LOG/export.log 2>&1; echo "export exit $? in $((SECONDS-T0)) s"
fi
timeout 2400 $PY -m rss_isaac_export.roundtrip $OUT > $LOG/roundtrip.log 2>&1; echo "roundtrip exit $?"
timeout 900 $IPY $D/code/rss_isaac_export/isaac_check.py $OUT --gpu 0 > $LOG/isaac_check.log 2>&1; echo "isaac_check exit $?"
timeout 900 $IPY $D/code/rss_isaac_export/grain_check.py $OUT --gpu 0 > $LOG/grain_check.log 2>&1; echo "grain_check exit $?"
