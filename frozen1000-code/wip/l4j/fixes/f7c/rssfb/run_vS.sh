#!/bin/bash
# run_vS.sh TAG STAGE : known-load set (soft contact ON) + tri2 settle on a staged robosimstudio (PYTHONPATH=STAGE)
cd ~/rss/fixes/f7c/rssfb; T=$1; PY=~/rss/robosimstudio/.venv/bin/python; export PYTHONPATH=$2; mkdir -p res_$T
$PY -c "import robosimstudio;print(robosimstudio.__file__)" > res_$T/which.txt 2>&1
timeout 1500 $PY tests/known_load.py 0.002 50 4 > res_$T/kl_2g_k50.out 2>&1 &
timeout 1500 $PY tests/known_load.py 0.002 200 4 > res_$T/kl_2g_k200.out 2>&1 &
timeout 1500 $PY tests/known_load.py 0.002 2000 4 > res_$T/kl_2g_k2000.out 2>&1 &
timeout 1500 $PY tests/known_load.py 0.05 50 4 > res_$T/kl_50g_k50.out 2>&1 &
wait
KL_LIFT=0 timeout 1500 $PY tests/known_load.py 0.2 0.5 3 > res_$T/kl_rest200g_k05.out 2>&1 &
KL_LIFT=0 timeout 1500 $PY tests/known_load.py 0.2 2000 3 > res_$T/kl_rest200g_k2000.out 2>&1 &
rm -rf res_$T/tw; cp -r ../tri2/staged_twin res_$T/tw; timeout 2400 $PY ../tri2/diag/probe_ef6f.py res_$T/tw 100 10 > res_$T/tri2.out 2>&1 &
wait; echo VDONE $T
