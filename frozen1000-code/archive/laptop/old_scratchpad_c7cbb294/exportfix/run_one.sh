#!/bin/bash
# run_one.sh <twin_dir> <out_dir> <gpu> : export with the DEV exporter copy, roundtrip, Isaac check (as the runner does)
set -u
D=/autodl-fs/data/rss/hosts/C/dev/exportfix; ROOT=/autodl-fs/data/rss/hosts/C
twin=$1; out=$2; gpu=$3
export CUDA_VISIBLE_DEVICES=$gpu OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
unset ROBOSIMSTUDIO_DEVICE
export PYTHONPATH=$D:$ROOT/robosimstudio
rm -rf $out; mkdir -p $out.logs
cd $ROOT/robosimstudio
timeout 1200 $ROOT/robosimstudio/.venv/bin/python -m rss_isaac_export $twin --out $out --settle 100 > $out.logs/export.log 2>&1; echo "export exit $?"
grep -m1 -o "rss_isaac_export/[a-z_]*.py" $out.logs/export.log | head -1
timeout 900 $ROOT/robosimstudio/.venv/bin/python -m rss_isaac_export.roundtrip $out > $out.logs/roundtrip.log 2>&1; echo "roundtrip exit $?"
timeout 900 $ROOT/isaac/bin/python $D/rss_isaac_export/isaac_check.py $out --gpu 0 > $out.logs/isaac_check.log 2>&1; echo "isaac exit $?"
