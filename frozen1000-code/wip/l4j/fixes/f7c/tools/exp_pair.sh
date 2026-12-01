#!/bin/bash
# fx7c: exp_pair.sh SID TWINREL [settle] -- export SID's twin with the private live-pipe copy (exp_old) and the patched one (exp_new)
F=~/rss/fixes/f7c; R=~/rss/film_reexport; W=$F/ws/$1; TW=$W/$2; ST=${3:-100}
export OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
RB=""; [ "$(python3 $R/tools/bag_family.py $TW)" = yes ] && RB="--cloth-rest-bend flat"
for V in old new; do O=$W/exp_$V; mkdir -p $O
  [ -f $O/isaac/scene.usda ] || (cd ~/rss/robosimstudio && PYTHONPATH=$F/pipe_$V:$R/tools/hooks:$HOME/rss/robosimstudio timeout 2400 .venv/bin/python -m rss_isaac_export $TW --out $O/isaac --settle $ST $RB > $O/export.log 2>&1)
  echo "EXP $1 $V $(tail -c 300 $O/export.log | tr '\n' ' ' | cut -c1-200)"
done
