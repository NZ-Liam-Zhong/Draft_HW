#!/bin/bash
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1
R=~/rss/film_reexport; T=$R/start_test2; S=$1; D=$T/$S
until [ -f $D/isaac/manifest.json ] && ! pgrep -f "out $D/isaac " > /dev/null; do sleep 20; done
rm -rf $D/isaac; cp -r $D/isaac_noapply $D/isaac 2>/dev/null || cp -r $D/isaac $D/isaac_noapply
timeout 900 ~/rss/isaac/bin/python $R/tools/fr_apply_start.py.new $D/isaac $D/in/start $D/in/twin > $D/apply.log 2>&1; echo "apply rc=$?" >> $D/apply.log
timeout 1200 ~/rss/isaac/bin/python $R/pipe/rss_isaac_export/isaac_check.py $D/isaac --gpu 0 > $D/isaac_check.log 2>&1; echo "check rc=$?" >> $D/isaac_check.log
echo "$S done" >> $T/summary2.txt
