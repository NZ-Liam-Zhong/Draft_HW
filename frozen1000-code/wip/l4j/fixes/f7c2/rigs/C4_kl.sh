#!/bin/bash
cd ~/rss/fixes/f7c2; export ROBOSIMSTUDIO_SUPERDEX_THREADS=4 PYTHONPATH=$PWD/stageC; PY=~/rss/robosimstudio/.venv/bin/python
KL=~/rss/fixes/f7c/rssfb/tests/known_load.py; T=kl/C3
timeout 1500 $PY $KL 0.05 50 4 > $T/kl_50g_k50.out 2>&1 &
KL_LIFT=0 timeout 1500 $PY $KL 0.2 0.5 3 > $T/kl_rest200g_k05.out 2>&1 &
KL_LIFT=0 timeout 1500 $PY $KL 0.2 2000 3 > $T/kl_rest200g_k2000.out 2>&1 &
KL_PULLX=0.002 timeout 1500 $PY ~/rss/fixes/f7c/rssfb/tests/known_load2.py 0.05 2000 3 > $T/kl2_x002.out 2>&1 &
wait; for f in $T/*.out; do echo "$f $(grep -o 'SUMMARY.*' $f | cut -c1-200)"; done; echo C4DONE
