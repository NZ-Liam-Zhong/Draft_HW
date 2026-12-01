#!/bin/bash
cd ~/rss/fixes/f7c2; export ROBOSIMSTUDIO_SUPERDEX_THREADS=4; PY=~/rss/robosimstudio/.venv/bin/python
run(){ tag=$1; shift; env "$@" timeout 900 $PY rigs/hammock.py rigs/hm_$tag.json 1.5 > rigs/hm_$tag.log 2>&1; echo "$tag $(grep -o '"through": {[^}]*}' rigs/hm_$tag.log) $(grep -o '"wall_s": [0-9.]*' rigs/hm_$tag.log)"; }
run trace HM_TRACE=1 & run dens10 HM_BAND_DENS=9500 & wait
run fpen1e7 HM_FILM_PEN=1e7 & run fpen1e10 HM_FILM_PEN=1e10 & wait
run bpen1e9 HM_BAND_PEN=1e9 & run drop0 HM_DROP=0.0 & wait
echo SWEEPDONE
