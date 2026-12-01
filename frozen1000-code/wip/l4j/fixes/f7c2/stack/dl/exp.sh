#!/bin/bash
# exp.sh TWIN OUT : kit v6 pipe export only (RSS settle 100, no Isaac) + stackcollapse scan
TW=$(readlink -f $1); D=$(readlink -f $2); rm -rf $D; mkdir -p $D; R=/tmp/tri1/kit6/x/film_reexport
export ROBOSIMSTUDIO_SUPERDEX_THREADS=4 PXR_WORK_THREAD_LIMIT=1
cd ~/rss/robosimstudio
s=$(date +%s)
PYTHONPATH=$R/pipe:$R/tools/hooks:$HOME/rss/robosimstudio timeout 2400 .venv/bin/python -m rss_isaac_export $TW --out $D/isaac --settle 100 > $D/export.log 2>&1
echo "rc=$? sec=$(( $(date +%s)-s ))" > $D/rc.txt
[ -f $D/isaac/scene.usda ] && .venv/bin/python /tmp/tri1/s8b05/tools_scan.py $D/isaac/scene.usda $(basename $D) > $D/scan.tsv 2>&1
echo DONE >> $D/rc.txt
