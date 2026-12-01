#!/bin/bash
set -u
D=$HOME/rss/dev/stage1
export CUDA_VISIBLE_DEVICES=${GPU:-1} OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1
unset ROBOSIMSTUDIO_DEVICE
export PYTHONPATH=$D/robosimstudio:$D
PY=$HOME/rss/robosimstudio/.venv/bin/python
cd $D/test_scene
$HOME/rss/isaac/bin/python $D/test_scene/isaac_pull.py $D/out/test_scene --gpu 0 > $D/logs/isaac_pull.log 2>&1; echo "isaac_pull $?" >> $D/logs/summary2.txt
$PY $D/test_scene/verify_rss.py $D/test_scene/verify_rss.gpu.json > $D/logs/verify_rss.gpu.log 2>&1; echo "verify_rss_gpu $?" >> $D/logs/summary2.txt
$PY - > $D/logs/generic.log 2>&1 <<'PYEOF'
import robosimstudio as rss
s = rss.Scene(cell="void", physics=rss.GENERIC)
s.add(rss.box(name="a", at=(0, 0, 0.025)))
s.add(rss.box(name="b", at=(0, 0, 0.075)))
s.add(rss.join("g", "a", "b"))
try:
    sim = s.build()
    print("BUILT", sim.mechanisms, sim.scene.program.summary())
except Exception as e:
    print("REFUSED", type(e).__name__, e)
PYEOF
echo "generic $?" >> $D/logs/summary2.txt
echo DONE >> $D/logs/summary2.txt
