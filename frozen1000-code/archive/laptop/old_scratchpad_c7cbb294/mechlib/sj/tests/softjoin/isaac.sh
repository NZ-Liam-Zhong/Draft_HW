#!/bin/bash
# usage: isaac.sh <twin dir with scene.py> <out dir>  -- export (dev copy first) + roundtrip + Isaac rest check, one GPU
D=/autodl-fs/data/rss/hosts/C/dev/mechlib
TW=$1; O=$2; mkdir -p $O
PY=/autodl-fs/data/rss/shared/robosimstudio/.venv/bin/python
IPY=/root/autodl-tmp/isaac/bin/python
export CUDA_VISIBLE_DEVICES=0 OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
export ROBOSIMSTUDIO_ASSETS=/autodl-fs/data/rss/shared/robosimstudio/assets
unset ROBOSIMSTUDIO_DEVICE
cd $D  # python -m puts the cwd first: the dev copy
rm -rf $O/isaac
(PYTHONPATH=$D timeout 1500 $PY -m rss_isaac_export $TW --out $O/isaac --settle 100 > $O/export.log 2>&1); echo "export exit $?"
if [ "$SKIP_RT" != 1 ]; then
(PYTHONPATH=$D timeout 900 $PY -m rss_isaac_export.roundtrip $O/isaac > $O/roundtrip.log 2>&1); echo "roundtrip exit $?"
fi
(PYTHONPATH=$D timeout 900 $IPY $D/rss_isaac_export/isaac_check.py $O/isaac --gpu 0 > $O/isaac_check.log 2>&1); echo "isaac_check exit $?"
