#!/bin/bash
# Stage-5 plug/button/switch gates on host C: RSS verify on GPU, export (+validate), roundtrip, isaac_check, and
# the Isaac behaviour script. Everything under /opt/rss/stage5 (C's local disk); GPU ${GPU:-0}.
set -u
D=/opt/rss/stage5
R=$D/results
O=$R/test_scene_export
GPU=${GPU:-0}
PY=~/rss/robosimstudio/.venv/bin/python
IPY=~/rss/isaac/bin/python
mkdir -p $R
export CUDA_VISIBLE_DEVICES=$GPU OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
unset ROBOSIMSTUDIO_DEVICE
step() { echo "== $1: exit $2"; }
if [ "${SKIP_VERIFY:-0}" != 1 ]; then
  (cd $D/test_scene && PYTHONPATH=$D/robosimstudio timeout 1500 $PY verify_rss.py $R/verify_rss.gpu.json > $R/verify_rss.gpu.log 2>&1); step verify_rss $?
fi
rm -rf $O
(cd $D/robosimstudio && PYTHONPATH=$D:$D/robosimstudio:$D/rss_mechanisms timeout 1200 $PY -m rss_isaac_export $D/test_scene --out $O --settle 100 > $R/export.log 2>&1); step export $?
(cd $D/robosimstudio && PYTHONPATH=$D:$D/robosimstudio timeout 900 $PY -m rss_isaac_export.roundtrip $O > $R/roundtrip.log 2>&1); step roundtrip $?
(cd $D/robosimstudio && PYTHONPATH=$D timeout 900 $IPY $D/rss_isaac_export/isaac_check.py $O --gpu 0 > $R/isaac_check.log 2>&1); step isaac_check $?
(cd $D/test_scene && PYTHONPATH=$D/rss_mechanisms timeout 900 $IPY isaac_devices.py $O --gpu 0 > $R/isaac_devices.log 2>&1); step isaac_devices $?
python3 - <<PYEOF
import json
O = "$O"
for n in ("validation", "roundtrip", "isaac_check", "isaac_devices"):
    try:
        print(n, "ok =", json.load(open(f"{O}/{n}.json")).get("ok"))
    except Exception as e:
        print(n, "missing:", e)
PYEOF
