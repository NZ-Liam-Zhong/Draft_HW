#!/bin/bash
# stage-only reruns after the teleport-hold patch (stageAS d.. ), sequential to keep l4j load low
cd ~/rss/fixes/f7c2; export ROBOSIMSTUDIO_SUPERDEX_THREADS=4 PYTHONPATH=$PWD/stageAS; PY=~/rss/robosimstudio/.venv/bin/python
for t in "m50 CH_MASS=0.05" "m200 CH_MASS=0.2"; do set -- $t; tag=$1; shift
  env "$@" timeout 1200 $PY rigs/charm.py rigs/abG1_${tag}_stage.json 3 > rigs/abG1_${tag}_stage.log 2>&1
  echo "$tag stage $(grep -o 'SUMMARY.*' rigs/abG1_${tag}_stage.log | cut -c1-400)"; done
bash kl/run_kl.sh ~/rss/fixes/f7c2/stageAS G1; echo KLDONE
D=~/rss/fixes/f7c2/dbg/gx1526; R=~/rss/robosimstudio; X=~/rss/rss_real2sim_pipeline
(cd $R && PYTHONPATH=~/rss/fixes/f7c2/stageA:$X:$R timeout 1500 .venv/bin/python -P $D/probe_dbg.py $D/tw $D/G.json 300 20 > $D/G.log 2>&1); tail -1 $D/G.log; echo GDONE
