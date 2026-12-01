#!/bin/bash
# fx7c: rest_var.sh SID LABEL 'ENV..' -- export newx (pipe_new) from the cmp twin with env_used + extra env, production isaac_check, + L1 on saved goal.
F=~/rss/fixes/f7c; R=~/rss/film_reexport; S=$1; L=$2; X=$3; C=$F/cmp/$S; O=$C/var/$L; mkdir -p $O
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600
eval export $(cat $C/env_used.txt) $X; echo "$(cat $C/env_used.txt) $X" > $O/env.txt
RB=""; if [ -n "$RSS_FR_REST_BEND" ]; then RB="--cloth-rest-bend $RSS_FR_REST_BEND"; elif [ "$(python3 $R/tools/bag_family.py $C/src/twin)" = yes ]; then RB="--cloth-rest-bend flat"; fi
[ -f $O/isaac/scene.usda ] || (cd ~/rss/robosimstudio && PYTHONPATH=$F/pipe_new:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1800 .venv/bin/python -m rss_isaac_export $C/src/twin --out $O/isaac --settle ${FR_SETTLE:-100} $RB > $O/export.log 2>&1)
[ -f $O/isaac/isaac_check.json ] || timeout 1200 ~/rss/isaac/bin/python $F/pipe_new/rss_isaac_export/isaac_check.py $O/isaac --gpu 0 > $O/check.log 2>&1
[ -f $C/goal/goal.json ] && [ ! -f $O/l1/level1_result.json ] && timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $O/isaac --twin $C/src/twin --goal $C/goal/goal.json --out $O/l1 > $O/l1.log 2>&1
echo VARDONE $S $L
