#!/bin/bash
# neartest.sh <sid> <margin_m> <min_kg>: exporter variant soft_uncap=near (robot links + bodies within margin of a
# deformable lose the cap; bodies lighter than min_kg keep it), rest check + one-item drop test; result line
S=$1; M=$2; K=$3; R=~/rss/film_reexport; D=$R/neartest/${S}_${M}_${K}_${NT_MODE:-near}_${RSS_SOFT_LIGHT_CAP:-x}; mkdir -p $R/neartest
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
cd ~/rss/robosimstudio
PYTHONPATH=$R/pipe:$HOME/rss/robosimstudio RSS_SOFT_UNCAP=${NT_MODE:-near} RSS_SOFT_UNCAP_MIN_KG=$K RSS_SOFT_UNCAP_MARGIN=$M timeout 1500 .venv/bin/python -m rss_isaac_export $R/src/$S/twin --out $D --settle 100 > $D.export.log 2>&1
timeout 1200 ~/rss/isaac/bin/python $R/pipe/rss_isaac_export/isaac_check.py $D --gpu 0 > $D.check.log 2>&1
P=$(python3 $R/tools/bag_pairs.py $R/src/$S/twin $D/manifest.json | cut -d, -f1)
timeout 900 ~/rss/isaac/bin/python $R/tools/bag_test.py --bundle $D --twin $R/src/$S/twin --pairs "$P" --mode drop --out $D/bag_drop.json > $D.bag.log 2>&1
python3 -c "
import json;r=json.load(open('$D/isaac_check.json'));b=json.load(open('$D/bag_drop.json'));m=json.load(open('$D/manifest.json'))['counts']
x=list(b['pairs'].values())[0]; e=x.get('end') or {}
cls='UNDER' if e.get('film_under_min') is not None and e['film_under_min']>e['item_bottom'] else ('on_top' if e.get('film_under_max') is not None and e['film_under_max']<=e['item_bottom']+0.001 else 'between' if e else x.get('verdict'))
print('$S'[:24],'margin $M min_kg $K','rest ok',r['ok'],'over_tol',r['n_bodies_over_rest_tol'],'max_drift_mm',round(1000*r['max_rest_drift_m'],2),'bag',cls,{k:v for k,v in m.items() if 'depen' in k})"
