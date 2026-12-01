#!/bin/bash
# A/B charm rig: base (live) vs stage, light (1.2 g) and heavy (200 g, 50 g)
cd ~/rss/fixes/f7c2; export ROBOSIMSTUDIO_SUPERDEX_THREADS=4; PY=~/rss/robosimstudio/.venv/bin/python
run(){ tag=$1; arm=$2; shift 2; if [ $arm = stage ]; then export PYTHONPATH=$PWD/${STAGE:-stageA}; else unset PYTHONPATH; fi
  env "$@" timeout 1200 $PY rigs/charm.py rigs/ab${SFX}_${tag}_$arm.json 3 > rigs/ab${SFX}_${tag}_$arm.log 2>&1
  echo "$tag $arm $(grep -o 'SUMMARY.*' rigs/ab${SFX}_${tag}_$arm.log | cut -c1-400)"; }
run c4 base & run c4 stage & wait
run m50 base CH_MASS=0.05 & run m50 stage CH_MASS=0.05 & wait
run m200 base CH_MASS=0.2 & run m200 stage CH_MASS=0.2 & wait
echo ABDONE
