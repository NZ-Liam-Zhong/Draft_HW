#!/bin/bash
cd ~/rss/fixes/f7c2; export ROBOSIMSTUDIO_SUPERDEX_THREADS=4 PYTHONPATH=$PWD/stageC; PY=~/rss/robosimstudio/.venv/bin/python
KL=~/rss/fixes/f7c/rssfb/tests/known_load.py; mkdir -p kl/C3
timeout 1500 $PY $KL 0.002 50 4 > kl/C3/kl_2g_k50.out 2>&1 &
timeout 1500 $PY $KL 0.002 2000 4 > kl/C3/kl_2g_k2000.out 2>&1 &
t0=$(date +%s); (cd ~/rss/robosimstudio && PYTHONPATH=$PYTHONPATH:$HOME/rss/robosimstudio timeout 2400 $PY -P -m unittest tests.test_mechanism_seal_cpu > ~/rss/fixes/f7c2/kl/C3/ut.out 2>&1); echo "ut $(( $(date +%s)-t0 ))s $(tail -1 kl/C3/ut.out)"
wait; grep -h SUMMARY kl/C3/kl_2g_*.out | cut -c1-200
D=~/rss/fixes/f7c2/dbg/gx1526; R=~/rss/robosimstudio; X=~/rss/rss_real2sim_pipeline
(cd $R && PYTHONPATH=~/rss/fixes/f7c2/stageC:$X:$R timeout 1500 .venv/bin/python -P $D/probe_dbg.py $D/tw $D/C3.json 300 20 > $D/C3.log 2>&1); echo "GX $(tail -1 $D/C3.log)"
echo C3DONE
