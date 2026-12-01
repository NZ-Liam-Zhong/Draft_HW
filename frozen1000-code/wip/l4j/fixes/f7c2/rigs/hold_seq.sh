#!/bin/bash
# stage-only reruns after the teleport-hold patch (stageAS d.. ), sequential to keep l4j load low
cd ~/rss/fixes/f7c2; export ROBOSIMSTUDIO_SUPERDEX_THREADS=4 PYTHONPATH=$PWD/stageAS; PY=~/rss/robosimstudio/.venv/bin/python
for t in "c4" "m50 CH_MASS=0.05" "m200 CH_MASS=0.2"; do set -- $t; tag=$1; shift
  env "$@" timeout 1200 $PY rigs/charm.py rigs/abH1_${tag}_stage.json 3 > rigs/abH1_${tag}_stage.log 2>&1
  echo "$tag stage $(grep -o 'SUMMARY.*' rigs/abH1_${tag}_stage.log | cut -c1-400)"; done
bash kl/run_kl.sh ~/rss/fixes/f7c2/stageAS H1; echo KLDONE
