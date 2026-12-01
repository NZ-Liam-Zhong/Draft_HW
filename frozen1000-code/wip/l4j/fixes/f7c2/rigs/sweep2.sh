#!/bin/bash
cd ~/rss/fixes/f7c2; export ROBOSIMSTUDIO_SUPERDEX_THREADS=4; PY=~/rss/robosimstudio/.venv/bin/python
run(){ tag=$1; shift; env "$@" timeout 900 $PY rigs/hammock.py rigs/hm_$tag.json 1.5 > rigs/hm_$tag.log 2>&1; echo "$tag $(grep -o '"through": {[^}]*}' rigs/hm_$tag.log) $(grep -o '"wall_s": [0-9.]*' rigs/hm_$tag.log)"; }
run smoff ROBOSIMSTUDIO_SOFT_COLLIDER_SMOOTHING=off & run sm1mm ROBOSIMSTUDIO_SOFT_COLLIDER_SMOOTHING=0.001 & wait
run sdf03 HM_SDFRES=0.0003 & run cetQ7 HM_SHELL_CET=EXPERIMENTAL_P1Q7 & wait
run cetQ16 HM_SHELL_CET=EXPERIMENTAL_P1Q16 & run c32Q6 HM_CELLS=32,28 HM_SHELL_CET=P1Q6 & wait
echo SWEEPDONE
