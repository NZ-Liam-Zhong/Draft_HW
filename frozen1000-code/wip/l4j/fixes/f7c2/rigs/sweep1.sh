#!/bin/bash
# variants of hammock rig, 2 at a time
cd ~/rss/fixes/f7c2; export ROBOSIMSTUDIO_SUPERDEX_THREADS=4; PY=~/rss/robosimstudio/.venv/bin/python
run(){ tag=$1; shift; env "$@" timeout 900 $PY rigs/hammock.py rigs/hm_$tag.json 1.5 > rigs/hm_$tag.log 2>&1; echo "$tag $(grep -o '"through": {[^}]*}' rigs/hm_$tag.log)"; }
run cetQ6 HM_SHELL_CET=P1Q6 & run pctQ6 HM_SHELL_PCT=P1Q6 & wait
run pctQ1 HM_SHELL_PCT=P1Q1 & run bandQ6 HM_BAND_SAMPLES=P1Q6 & wait
run r3 HM_R=0.003 & run cells32 HM_CELLS=32,28 & wait
run pctQ12 HM_SHELL_PCT=EXPERIMENTAL_P1Q12 & run cetQ12 HM_SHELL_CET=EXPERIMENTAL_P1Q12 & wait
echo SWEEPDONE
