#!/bin/bash
# option C (implicit ridden contact) rigs on stageC, sequential to keep l4j load low
cd ~/rss/fixes/f7c2; export ROBOSIMSTUDIO_SUPERDEX_THREADS=4 PYTHONPATH=$PWD/stageC; PY=~/rss/robosimstudio/.venv/bin/python
D=~/rss/fixes/f7c2/dbg/gx1526; R=~/rss/robosimstudio; X=~/rss/rss_real2sim_pipeline
(cd $R && PYTHONPATH=~/rss/fixes/f7c2/stageC:$X:$R timeout 1500 .venv/bin/python -P $D/probe_dbg.py $D/tw $D/C.json 300 20 > $D/C.log 2>&1); echo "GX $(tail -1 $D/C.log)"
for t in "c4" "m50 CH_MASS=0.05" "m200 CH_MASS=0.2"; do set -- $t; tag=$1; shift
  env "$@" timeout 1200 $PY rigs/charm.py rigs/abC1_${tag}_stage.json 3 > rigs/abC1_${tag}_stage.log 2>&1
  echo "$tag stage $(grep -o 'SUMMARY.*' rigs/abC1_${tag}_stage.log | cut -c1-400)"; done
bash kl/run_kl.sh ~/rss/fixes/f7c2/stageC C1; echo KLDONE
