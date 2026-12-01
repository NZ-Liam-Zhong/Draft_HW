#!/bin/bash
# tfexp.sh SID ARM OUT : export ts/src/SID/twin with tf/pipe_ARM (live-job settings: settle 100, no bend flag)
S=$1; A=$2; O=$3; mkdir -p $O
export OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 RSS_SOFT_X=default
cd ~/rss/robosimstudio && PYTHONPATH=$HOME/rss/fixes/f7c/tf/pipe_$A:$HOME/rss/fixes/f7c/ts/pool/pkgdir/hooks:$HOME/rss/robosimstudio timeout 1800 .venv/bin/python -m rss_isaac_export $HOME/rss/fixes/f7c/ts/src/$S/twin --out $O/isaac --settle 100 > $O/export.log 2>&1
echo "EXPDONE $S $A $?"
