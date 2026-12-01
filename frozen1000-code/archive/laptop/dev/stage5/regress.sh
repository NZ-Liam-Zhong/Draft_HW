#!/bin/bash
# Stage-1, stage-3 and stage-4 test scenes again, on the stage-5 code: RSS verify (GPU), export, roundtrip,
# isaac_check and each stage's Isaac behaviour script. Copies of the scenes under /opt/rss/stage5/regress; GPU ${GPU:-0}.
set -u
D=/opt/rss/stage5
GPU=${GPU:-0}
PY=~/rss/robosimstudio/.venv/bin/python
IPY=~/rss/isaac/bin/python
export CUDA_VISIBLE_DEVICES=$GPU OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
unset ROBOSIMSTUDIO_DEVICE
for st in ${STAGES:-stage1 stage3 stage4}; do
  S=$D/regress/${st}_scene; R=$D/results/${st}_regress; O=$R/export; mkdir -p $R; rm -rf $O
  case $st in stage1) script=isaac_pull.py;; stage3) script=isaac_screw.py;; stage4) script=isaac_seal.py;; esac
  (cd $S && PYTHONPATH=$D/robosimstudio timeout 1500 $PY verify_rss.py $R/verify_rss.gpu.json > $R/verify_rss.log 2>&1); echo "== $st verify_rss: exit $?"
  (cd $D/robosimstudio && PYTHONPATH=$D:$D/robosimstudio:$D/rss_mechanisms timeout 1200 $PY -m rss_isaac_export $S --out $O --settle 100 > $R/export.log 2>&1); echo "== $st export: exit $?"
  (cd $D/robosimstudio && PYTHONPATH=$D:$D/robosimstudio timeout 900 $PY -m rss_isaac_export.roundtrip $O > $R/roundtrip.log 2>&1); echo "== $st roundtrip: exit $?"
  (cd $D/robosimstudio && PYTHONPATH=$D timeout 900 $IPY $D/rss_isaac_export/isaac_check.py $O --gpu 0 > $R/isaac_check.log 2>&1); echo "== $st isaac_check: exit $?"
  (cd $S && PYTHONPATH=$D/rss_mechanisms timeout 900 $IPY $script $O --gpu 0 > $R/isaac_script.log 2>&1); echo "== $st $script: exit $?"
  for n in validation roundtrip isaac_check isaac_pull isaac_screw isaac_seal; do
    [ -f $O/$n.json ] && python3 -c "import json; print('  $n ok =', json.load(open('$O/$n.json')).get('ok'))"
  done
  python3 -c "import json; print('  verify_rss ok =', json.load(open('$R/verify_rss.gpu.json')).get('ok'))" 2>/dev/null
done
