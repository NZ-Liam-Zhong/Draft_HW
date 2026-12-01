#!/bin/bash
# exp.sh <twin> <out> <gpu> [lib=dev|prod] : export (settle 100) + roundtrip + isaac_check + grain_check,
# with the private dev library + exporter first on PYTHONPATH (lib=dev) or the shared ones (lib=prod).
twin=$1; out=$2; gpu=$3; lib=${4:-dev}
D=/home/rss/rss/dev/cable; R=/home/rss/rss; PY=$R/robosimstudio/.venv/bin/python; ISAAC=$R/isaac/bin/python
export CUDA_VISIBLE_DEVICES=$gpu OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
export ROBOSIMSTUDIO_RENDERER=tiled TMPDIR=$HOME/tmp ROBOSIMSTUDIO_ASSETS=/autodl-fs/data/rss/shared/robosimstudio/assets
if [ $lib = dev ]; then export PYTHONPATH=$D/lib; CHK=$D/lib/rss_isaac_export; cd $D/lib
else export PYTHONPATH=$R/rss_real2sim_pipeline:$R/robosimstudio; CHK=$R/rss_real2sim_pipeline/rss_isaac_export; cd $R/robosimstudio; fi
logs=$out.logs; rm -rf $out $logs; mkdir -p $logs
t() { local s=$(date +%s); "$@"; local e=$?; echo "exit $e in $(( $(date +%s)-s )) s"; return $e; }
echo "== export";  t nice -n 10 timeout 1500 $PY -m rss_isaac_export $twin --out $out --settle 100 > $logs/isaac_export.log 2>&1
[ -n "$NO_RT" ] || { echo "== roundtrip"; t nice -n 10 timeout 900 $PY -m rss_isaac_export.roundtrip $out > $logs/isaac_roundtrip.log 2>&1; }
echo "== isaac_check"; t nice -n 10 timeout 900 $ISAAC $CHK/isaac_check.py $out --gpu 0 > $logs/isaac_check.log 2>&1
echo "== grain_check"; t nice -n 10 timeout 900 $ISAAC $CHK/grain_check.py $out --gpu 0 > $logs/grain_check.log 2>&1
for n in validation roundtrip isaac_check grain_check; do
  $PY -c "import json,sys;j=json.load(open(sys.argv[1]));print(sys.argv[2],\"ok=\",j.get(\"ok\"),j.get(\"tolerance\",\"\"),j.get(\"max_rest_drift_m\",\"\"),j.get(\"max_start_pose_error_m\",\"\"),j.get(\"max_rope_drift_m\",\"\"))" $out/$n.json $n 2>/dev/null || echo "$n missing"; done
echo EXPORT_DONE
