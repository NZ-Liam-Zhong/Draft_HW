#!/bin/bash
# lane.sh <scene> <latch> <gpu> [test args...]: latch scene test, baseline export of the original (prod pipeline),
# export of the latch scene with the dev library + exporter, roundtrip, isaac_check, grain_check, Isaac latch test
sc=$1; latch=$2; gpu=$3; shift 3
D=/home/rss/rss/dev/latch; R=~/rss; PY=$R/robosimstudio/.venv/bin/python; ISAAC=$R/isaac/bin/python
O=$D/out/$sc; mkdir -p $O
[ -z "$SKIP_PRE" ] && GPU=$gpu $D/run.sh $D/tests/latch_scene_test.py $D/scenes/$sc/twin $latch "$@" > $O/scene_test.log 2>&1; echo "scene_test exit $?"
[ -z "$SKIP_PRE" ] && bash $R/runner/export_e.sh $D/orig/$sc/twin $O/isaac_baseline $gpu > $O/baseline.log 2>&1; echo baseline; tail -5 $O/baseline.log
export CUDA_VISIBLE_DEVICES=$gpu OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
export PYTHONPATH=$D/lib ROBOSIMSTUDIO_RENDERER=tiled TMPDIR=$HOME/tmp
out=$O/isaac_latch; rm -rf $out; mkdir -p $out.logs; cd $D/lib  # not the shared checkout: python -m puts the cwd first
timeout 1200 $PY -m rss_isaac_export $D/scenes/$sc/twin --out $out --settle 100 > $out.logs/isaac_export.log 2>&1; echo "export exit $?"
timeout 900 $PY -m rss_isaac_export.roundtrip $out > $out.logs/isaac_roundtrip.log 2>&1; echo "roundtrip exit $?"
timeout 900 $ISAAC $D/lib/rss_isaac_export/isaac_check.py $out --gpu 0 > $out.logs/isaac_check.log 2>&1; echo "isaac_check exit $?"
timeout 900 $ISAAC $D/lib/rss_isaac_export/grain_check.py $out --gpu 0 > $out.logs/grain_check.log 2>&1; echo "grain_check exit $?"
timeout 900 $ISAAC $D/tests/isaac_latch_test.py $out $latch --gpu 0 $ISAAC_ARGS > $out.logs/isaac_latch_test.log 2>&1; echo "isaac_latch_test exit $?"
for n in validation roundtrip isaac_check grain_check isaac_latch_test; do
  $PY -c "import json,sys;j=json.load(open(sys.argv[1]));print(sys.argv[2],'ok=',j.get('ok',j.get('all_ok')))" $out/$n.json $n 2>/dev/null || echo "$n missing"; done
echo LANE_DONE
