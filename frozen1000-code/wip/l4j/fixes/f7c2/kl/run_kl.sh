#!/bin/bash
# f7c known-load set + seal unit tests on a staged robosimstudio. run_kl.sh STAGE_DIR TAG
cd ~/rss/fixes/f7c2/kl; S=$1; T=$2; PY=~/rss/robosimstudio/.venv/bin/python; export PYTHONPATH=$S ROBOSIMSTUDIO_SUPERDEX_THREADS=4; mkdir -p $T
KL=~/rss/fixes/f7c/rssfb/tests/known_load.py
timeout 1500 $PY $KL 0.002 50 4 > $T/kl_2g_k50.out 2>&1 &
timeout 1500 $PY $KL 0.002 2000 4 > $T/kl_2g_k2000.out 2>&1 &
timeout 1500 $PY $KL 0.05 50 4 > $T/kl_50g_k50.out 2>&1 &
wait
KL_LIFT=0 timeout 1500 $PY $KL 0.2 0.5 3 > $T/kl_rest200g_k05.out 2>&1 &
KL_LIFT=0 timeout 1500 $PY $KL 0.2 2000 3 > $T/kl_rest200g_k2000.out 2>&1 &
KL_PULLX=0.002 timeout 1500 $PY ~/rss/fixes/f7c/rssfb/tests/known_load2.py 0.05 2000 3 > $T/kl2_x002.out 2>&1 &
wait
(cd ~/rss/robosimstudio && PYTHONPATH=$S:$HOME/rss/robosimstudio timeout 2400 $PY -P -c "import robosimstudio,sys; print(\"RSSPATH\", robosimstudio.__file__); import unittest; unittest.main(module=None, argv=[\"x\", \"tests.test_mechanism_seal_cpu\"])" > ~/rss/fixes/f7c2/kl/$T/ut.out 2>&1)
echo KLDONE $T
