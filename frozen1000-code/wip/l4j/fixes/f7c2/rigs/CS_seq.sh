#!/bin/bash
cd ~/rss/fixes/f7c2; export ROBOSIMSTUDIO_SUPERDEX_THREADS=4 PYTHONPATH=$PWD/stageCS; PY=~/rss/robosimstudio/.venv/bin/python; mkdir -p kl/CS1
timeout 1500 $PY ~/rss/fixes/f7c/rssfb/tests/known_load.py 0.002 50 4 > kl/CS1/kl_2g_k50.out 2>&1 &
timeout 1200 $PY rigs/charm.py rigs/abCS1_c4_stage.json 3 > rigs/abCS1_c4_stage.log 2>&1
wait; echo "kl $(grep -o 'SUMMARY.*' kl/CS1/kl_2g_k50.out | cut -c1-200)"; echo "c4 $(grep -o '"max_abs_dz_mm[^}]*}' rigs/abCS1_c4_stage.log)"
(cd ~/rss/robosimstudio && PYTHONPATH=$PYTHONPATH:$HOME/rss/robosimstudio timeout 2400 $PY -P -m unittest tests.test_mechanism_seal_cpu > ~/rss/fixes/f7c2/kl/CS1/ut.out 2>&1); echo "ut $(grep -E '^(OK|FAILED)' kl/CS1/ut.out)"; echo CSDONE
