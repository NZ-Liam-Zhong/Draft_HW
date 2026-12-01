#!/bin/bash
cd ~/rss/fixes/f7c2; export ROBOSIMSTUDIO_SUPERDEX_THREADS=4; PY=~/rss/robosimstudio/.venv/bin/python
run(){ tag=$1; arm=$2; shift 2; if [ $arm = stage ]; then export PYTHONPATH=$PWD/${STAGE:-stageA}; else unset PYTHONPATH; fi
  env "$@" timeout 1200 $PY rigs/charm.py rigs/abA7_${tag}_$arm.json 3 > rigs/abA7_${tag}_$arm.log 2>&1
  echo "$tag $arm $(grep -o 'SUMMARY.*' rigs/abA7_${tag}_$arm.log | cut -c1-600)"; }
run lift stage CH_LIFT=0.03 & run lift base CH_LIFT=0.03 & wait
run away stage CH_AWAY=0.15 & run away base CH_AWAY=0.15 & wait
echo ABDONE
