#!/bin/bash
# the dev exporter + isaac_check on the ORIGINAL twins (no latch): must match the production baseline
D=/home/rss/rss/dev/latch; PY=~/rss/robosimstudio/.venv/bin/python; ISAAC=~/rss/isaac/bin/python
one() { sc=$1; gpu=$2; out=$D/out/$sc/isaac_devexp_orig; rm -rf $out; mkdir -p $out.logs; cd $D/lib
  export CUDA_VISIBLE_DEVICES=$gpu OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 PYTHONPATH=$D/lib ROBOSIMSTUDIO_RENDERER=tiled TMPDIR=$HOME/tmp
  timeout 1200 $PY -m rss_isaac_export $D/orig/$sc/twin --out $out --settle 100 > $out.logs/export.log 2>&1
  timeout 900 $ISAAC $D/lib/rss_isaac_export/isaac_check.py $out --gpu 0 > $out.logs/isaac_check.log 2>&1; }
one egoinfinity__Video_19ca7eaac0d2 1 &
one egoinfinity__9b910aa3bfdd482faac19d53429aa36a 2 &
one egoinfinity__2e22c742133f4828a66e53838d0c9179 0 &
wait
cd $D/lib; CUDA_VISIBLE_DEVICES=1 OMNI_KIT_ACCEPT_EULA=YES timeout 600 $ISAAC $D/tests/isaac_latch_test.py $D/out/egoinfinity__Video_19ca7eaac0d2/isaac_latch printer_sleep --gpu 0 --force 8 > $D/out/egoinfinity__Video_19ca7eaac0d2/isaac_latch.logs/isaac_latch_test.log 2>&1
echo REGRESS_DONE
