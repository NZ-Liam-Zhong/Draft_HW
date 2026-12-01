#!/bin/bash
# export_dev.sh <twin_dir> <out_dir> <gpu> [settle=100] : copy of ~/rss/runner/export_e.sh with the DEV exporter
# ($DEV_TREE, default ~/rss/dev/seal/dev) first on PYTHONPATH; the gate is the SHARED isaac_check.py (production).
twin=$1; out=$2; gpu=$3; settle=${4:-100}
R=~/rss; REPO=$R/robosimstudio; PIPE=$R/rss_real2sim_pipeline; PY=$REPO/.venv/bin/python; ISAAC=$R/isaac/bin/python
DEV=${DEV_TREE:-$R/dev/seal/dev}
export CUDA_VISIBLE_DEVICES=$gpu OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 NUMBA_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
export PYTHONPATH=$DEV:$PIPE:$REPO ROBOSIMSTUDIO_RENDERER=${ROBOSIMSTUDIO_RENDERER:-tiled} TMPDIR=$HOME/tmp
logs=$out.logs; rm -rf $out $logs; mkdir -p $logs; cd $REPO
t() { local s=$(date +%s); "$@"; local e=$?; echo "exit $e in $(( $(date +%s)-s )) s"; return $e; }
$PY -c "import rss_isaac_export,sys;print(\"exporter:\",rss_isaac_export.__file__)"
echo "== export";     t timeout 1200 $PY -m rss_isaac_export $twin --out $out --settle $settle > $logs/isaac_export.log 2>&1
echo "== roundtrip";  [ -n "$SKIP_RT" ] && echo skipped || t timeout 900 $PY -m rss_isaac_export.roundtrip $out > $logs/isaac_roundtrip.log 2>&1
echo "== isaac_check"; t timeout 900 $ISAAC $PIPE/rss_isaac_export/isaac_check.py $out --gpu 0 > $logs/isaac_check.log 2>&1
echo "== grain_check"; [ -n "$SKIP_GRAIN" ] && echo skipped || t timeout 900 $ISAAC $PIPE/rss_isaac_export/grain_check.py $out --gpu 0 > $logs/grain_check.log 2>&1
for n in validation roundtrip isaac_check grain_check; do
  $PY -c "import json,sys;j=json.load(open(sys.argv[1]));print(sys.argv[2],\"ok=\",j.get(\"ok\"),j.get(\"tolerance\",\"\"))" $out/$n.json $n 2>/dev/null || echo "$n missing"; done
echo EXPORT_DONE
