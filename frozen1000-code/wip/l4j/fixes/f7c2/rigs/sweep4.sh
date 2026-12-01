#!/bin/bash
cd ~/rss/fixes/f7c2; export ROBOSIMSTUDIO_SUPERDEX_THREADS=4; PY=~/rss/robosimstudio/.venv/bin/python
run(){ tag=$1; shift; env "$@" timeout 1200 $PY rigs/hammock.py rigs/hm_$tag.json 3 > rigs/hm_$tag.log 2>&1; echo "$tag $(grep -o '"through": {[^}]*}' rigs/hm_$tag.log) $(grep -o '"wall_s": [0-9.]*' rigs/hm_$tag.log)"; }
F=1,1,1,1,1,1; S=.45,.45,.45,.45,.45,.45
run g6F HM_SCALES=$F & run g6S HM_SCALES=$S & run g6Fr HM_SCALES=$F HM_ROT0=20 & wait
run g6FQ12 HM_SCALES=$F HM_SHELL_CET=EXPERIMENTAL_P1Q12 & run g6SQ12 HM_SCALES=$S HM_SHELL_CET=EXPERIMENTAL_P1Q12 & run g6Fd0 HM_SCALES=$F HM_DROP=0 & wait
echo SWEEPDONE
