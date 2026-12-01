#!/bin/bash
# fx7c: bs_run.sh SRC OUT PIPE -- export a film_reexport src twin with PIPE, production isaac_check, L1 on SRC/goal.json (flat rest bend, as shipped)
F=~/rss/fixes/f7c; R=~/rss/film_reexport; S=$1; O=$2; P=$3; mkdir -p $O
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600
[ -f $O/isaac/scene.usda ] || (cd ~/rss/robosimstudio && PYTHONPATH=$P:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1800 .venv/bin/python -m rss_isaac_export $S/twin --out $O/isaac --settle 100 --cloth-rest-bend flat > $O/export.log 2>&1)
[ -f $O/isaac/isaac_check.json ] || timeout 1200 ~/rss/isaac/bin/python $P/rss_isaac_export/isaac_check.py $O/isaac --gpu 0 > $O/check.log 2>&1
[ -f $O/l1/level1_result.json ] || timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $O/isaac --twin $S/twin --goal $S/goal.json --out $O/l1 > $O/l1.log 2>&1
echo BSDONE
