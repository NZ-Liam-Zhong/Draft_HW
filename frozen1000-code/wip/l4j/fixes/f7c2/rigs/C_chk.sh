#!/bin/bash
cd ~/rss/fixes/f7c2; export ROBOSIMSTUDIO_SUPERDEX_THREADS=4 PYTHONPATH=$PWD/stageC; PY=~/rss/robosimstudio/.venv/bin/python
for sw in implicit explicit; do
  ROBOSIMSTUDIO_RIDDEN_CONTACT=$sw timeout 1200 $PY rigs/charm.py rigs/abC2_c4_$sw.json 3 > rigs/abC2_c4_$sw.log 2>&1
  echo "c4 $sw $(grep -o '"max_abs_dz_mm[^}]*}' rigs/abC2_c4_$sw.log)"
  t0=$(date +%s); (cd ~/rss/robosimstudio && ROBOSIMSTUDIO_RIDDEN_CONTACT=$sw PYTHONPATH=$PYTHONPATH:$HOME/rss/robosimstudio timeout 2400 $PY -P -m unittest tests.test_mechanism_seal_cpu > ~/rss/fixes/f7c2/kl/C1/ut_$sw.out 2>&1); echo "ut $sw $(( $(date +%s)-t0 ))s $(tail -1 kl/C1/ut_$sw.out)"
done
