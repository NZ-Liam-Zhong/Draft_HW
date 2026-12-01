#!/bin/bash
# run_v.sh TAG : known-load set + unittest + tri2 settle on the staged robosimstudio (PYTHONPATH=stage)
cd ~/rss/fixes/f7c/rssfb; T=$1; PY=~/rss/robosimstudio/.venv/bin/python; export PYTHONPATH=$PWD/stage; mkdir -p res_$T
timeout 1500 $PY tests/known_load.py 0.002 50 4 > res_$T/kl_2g_k50.out 2>&1 &
timeout 1500 $PY tests/known_load.py 0.002 2000 4 > res_$T/kl_2g_k2000.out 2>&1 &
timeout 1500 $PY tests/known_load.py 0.05 50 4 > res_$T/kl_50g_k50.out 2>&1 &
KL_LIFT=0 timeout 1500 $PY tests/known_load.py 0.2 0.5 3 > res_$T/kl_rest200g_k05.out 2>&1 &
KL_LIFT=0 timeout 1500 $PY tests/known_load.py 0.2 2000 3 > res_$T/kl_rest200g_k2000.out 2>&1 &
wait
(cd ~/rss/robosimstudio && timeout 2400 $PY -m unittest tests.test_mechanism_seal_cpu > ~/rss/fixes/f7c/rssfb/res_$T/ut.out 2>&1) &
rm -rf res_$T/tw; cp -r ../tri2/staged_twin res_$T/tw; timeout 2400 $PY ../tri2/diag/probe_ef6f.py res_$T/tw 100 10 > res_$T/tri2.out 2>&1 &
wait; echo VDONE $T
