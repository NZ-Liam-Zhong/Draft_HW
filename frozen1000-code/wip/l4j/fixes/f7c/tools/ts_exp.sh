#!/bin/bash
# fx7c tapestick: ts_exp.sh SRC OUT PIPE -- export twin with PIPE (as film pipe), no check/L1
R=~/rss/film_reexport; S=$1; O=$2; P=$3; mkdir -p $O
export OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
cd ~/rss/robosimstudio && PYTHONPATH=$P:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1800 .venv/bin/python -m rss_isaac_export $S/twin --out $O/isaac --settle ${SETTLE:-100} --cloth-rest-bend flat > $O/export.log 2>&1
echo "EXPDONE $?"
