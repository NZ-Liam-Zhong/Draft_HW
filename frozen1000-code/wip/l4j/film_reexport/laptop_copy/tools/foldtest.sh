#!/bin/bash
# basetest.sh <sid>: re-export with the CURRENT UNPATCHED exporter (patch_eval/PIPE_X) + rest check: separates a
# patch regression from a difference of the current exporter / re-settle vs the shipped bundle
S=$1; R=~/rss/film_reexport; D=$R/foldtest/$S; mkdir -p $R/src/$S $R/foldtest
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
[ -f $R/src/$S/twin/scene.py ] || gsutil -q -m cp -r gs://rss-frozen1000-sync/film_reexport/src/$S/isaac gs://rss-frozen1000-sync/film_reexport/src/$S/twin $R/src/$S/
cd ~/rss/robosimstudio
PYTHONPATH=$R/pipe:$HOME/rss/robosimstudio RSS_SOFT_UNCAP=off timeout 1500 .venv/bin/python -m rss_isaac_export $R/src/$S/twin --out $D --settle 100 > $D.export.log 2>&1
timeout 1200 ~/rss/isaac/bin/python $R/pipe/rss_isaac_export/isaac_check.py $D --gpu 0 > $D.check.log 2>&1
python3 -c "import json;r=json.load(open('$D/isaac_check.json'));print('fold-only(uncap off)', 'ok', r['ok'], 'over_tol', r['n_bodies_over_rest_tol'], 'max_drift_mm', round(1000*r['max_rest_drift_m'],2), [ (x['body'].rsplit('/',1)[-1], x['drift_m']) for x in r['worst_drift'][:3]])"
