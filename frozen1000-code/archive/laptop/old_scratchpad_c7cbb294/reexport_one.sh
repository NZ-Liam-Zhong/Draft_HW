#!/bin/bash
# reexport_one.sh <scene_id> : Isaac export + gates exactly as the runner does (rss_isaac_export --settle 100,
# roundtrip, isaac_check, grain_check), with the 2026-11-11 object-naming fix. Output /ephemeral/reexport/<sid>/isaac.
sid=$1; R=~/rss; REPO=$R/robosimstudio; PIPE=$R/rss_real2sim_pipeline; PY=$REPO/.venv/bin/python; ISAAC=$R/isaac/bin/python
twin=/ephemeral/reexport/$sid/twin; out=/ephemeral/reexport/$sid/isaac; logs=/ephemeral/reexport/$sid/logs
export OMNI_KIT_ACCEPT_EULA=YES ROBOSIMSTUDIO_SUPERDEX_THREADS=4 PYTHONPATH=$PIPE:$REPO TMPDIR=/ephemeral/tmp
rm -rf $out $logs; mkdir -p $logs; cd $REPO
timeout 1500 $PY -m rss_isaac_export $twin --out $out --settle 100 > $logs/isaac_export.log 2>&1; e=$?
timeout 900 $PY -m rss_isaac_export.roundtrip $out > $logs/isaac_roundtrip.log 2>&1
timeout 900 $ISAAC $PIPE/rss_isaac_export/isaac_check.py $out --gpu 0 > $logs/isaac_check.log 2>&1
timeout 900 $ISAAC $PIPE/rss_isaac_export/grain_check.py $out --gpu 0 > $logs/grain_check.log 2>&1
python3 -c "
import json,sys
o=sys.argv[1]; r={}
for n in ('validation','isaac_check','grain_check','roundtrip'):
    try: d=json.load(open(f'{o}/{n}.json')); r[n]=d.get('ok'); r[n+'_tol']=d.get('tolerance')
    except Exception: r[n]=None
print('RESULT', sys.argv[2], 'export_exit', sys.argv[3], json.dumps(r))" $out $sid $e
