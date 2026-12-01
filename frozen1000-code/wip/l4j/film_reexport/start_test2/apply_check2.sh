#!/bin/bash
# export (if needed) + apply + strict check; never deletes an export without a copy
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1
R=~/rss/film_reexport; T=$R/start_test2; S=$1; D=$T/$S
if [ ! -f $D/isaac_noapply/manifest.json ]; then
  ( cd ~/rss/robosimstudio; PYTHONPATH=$R/pipe:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1500 .venv/bin/python -m rss_isaac_export $D/in/twin --out $D/isaac_noapply --settle 100 > $D/export.log 2>&1 )
fi
[ -f $D/isaac_noapply/manifest.json ] || { echo "$S export_failed" >> $T/summary2.txt; exit 1; }
rm -rf $D/isaac; cp -r $D/isaac_noapply $D/isaac
timeout 1800 ~/rss/isaac/bin/python $R/tools/fr_apply_start.py.new $D/isaac $D/in/start $D/in/twin > $D/apply.log 2>&1; echo "apply rc=$?" >> $D/apply.log
timeout 1200 ~/rss/isaac/bin/python $R/pipe/rss_isaac_export/isaac_check.py $D/isaac --gpu 0 > $D/isaac_check.log 2>&1; echo "check rc=$?" >> $D/isaac_check.log
echo "$S done" >> $T/summary2.txt
