#!/bin/bash
# variant_l1.sh <sid> <label> <pipe: film|shared> [extra exporter args...]: export variant + isaac_check + saved L1 goal
S=$1; L=$2; P=$3; shift 3; R=~/rss/film_reexport; D=$R/variants/$S/$L; mkdir -p $D
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
PP=$R/pipe; [ $P = shared ] && PP=$HOME/rss/rss_real2sim_pipeline
TW=$R/src/$S/twin; [ -d $R/src/$S/fixed_twin ] && TW=$R/src/$S/fixed_twin
[ -f $TW/scene.py ] || mkdir -p $R/src/$S && gsutil -q -m cp -r gs://rss-frozen1000-sync/film_reexport/src/$S/isaac gs://rss-frozen1000-sync/film_reexport/src/$S/twin $R/src/$S/
cd ~/rss/robosimstudio
PYTHONPATH=$PP:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1500 .venv/bin/python -m ${FR_EXPORT_MOD:-rss_isaac_export} $TW --out $D/isaac --settle 100 "$@" > $D/export.log 2>&1
timeout 1200 ~/rss/isaac/bin/python $PP/rss_isaac_export/isaac_check.py $D/isaac --gpu 0 > $D/check.log 2>&1
G=${FR_GOAL:-$R/src/$S/goal.json}; [ -f $G ] || gsutil -q cp gs://rss-frozen1000-sync/from_gcp/doability_level1/$S/doability/goal.json $G
timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $D/isaac --twin $TW --goal $G --out $D/l1 > $D/l1.log 2>&1
python3 $R/tools/l1_summary.py $D/l1/level1_result.json $D/isaac/isaac_check.json "$L" || python3 -c "
import json;r=json.load(open('$D/l1/level1_result.json'));c=json.load(open('$D/isaac/isaac_check.json'))
up=[(x['check']['args']['a'],round(x['value'],3)) for x in r['checks'] if x['check'].get('measure')=='upright']
print('$L', 'rest ok', c['ok'], 'L1', sum(1 for x in r['checks'] if x.get('pass')),'/',len(r['checks']), 'upright', up)"
