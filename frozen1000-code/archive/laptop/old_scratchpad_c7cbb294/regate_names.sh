#!/bin/bash
# Re-export named batch scenes with the current exporter, rerun the gates, update status.json's isaac block.
# usage: regate_names.sh <gpu> <name> [<name> ...]     (name = <scene_id>__codex)
R=~/rss; PY=$R/robosimstudio/.venv/bin/python; ISAAC=$R/isaac/bin/python; GPU=$1; shift
export PYTHONPATH=$R/rss_real2sim_pipeline OMNI_KIT_ACCEPT_EULA=YES CUDA_VISIBLE_DEVICES=$GPU
for n in "$@"; do t=$R/robosimstudio/examples/live/twins/$n; res=$R/results/$n; out=$res/isaac; rm -rf $out; mkdir -p $out
  for k in 1 2 3; do ( cd $R/robosimstudio && timeout 1200 $PY -m rss_isaac_export $t --out $out ) > $R/runner/logs/$n/isaac_export.log 2>&1; [ $? -le 1 ] && break; done
  for k in 1 2 3; do ( cd $R/robosimstudio && timeout 900 $PY -m rss_isaac_export.roundtrip $out ) > $R/runner/logs/$n/isaac_roundtrip.log 2>&1; r=$?; [ $r -le 1 ] && break; done
  timeout 900 $ISAAC $R/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py $out --gpu 0 > $R/runner/logs/$n/isaac_check.log 2>&1
  timeout 900 $ISAAC $R/rss_real2sim_pipeline/rss_isaac_export/grain_check.py $out --gpu 0 > $R/runner/logs/$n/grain_check.log 2>&1
  $PY - $res <<'P'
import json,sys
res=sys.argv[1]; s=json.load(open(res+'/status.json')); i=s.setdefault('isaac',{})
for k in ('validation','roundtrip','isaac_check','grain_check'):
    try: i[f'{k}_ok']=json.load(open(f'{res}/isaac/{k}.json')).get('ok')
    except Exception: i[f'{k}_ok']=None
i['regated']=True; json.dump(s,open(res+'/status.json','w'),indent=2,ensure_ascii=False)
j=json.load(open(res+'/isaac/isaac_check.json'))
print(s['name'], {k:(round(v,4) if isinstance(v,float) else v) for k,v in j.items() if k in ('ok','rigid_ok','deformables_ok','max_start_pose_error_m','max_rest_drift_m')}, [ (w['body'].split('/')[-1], w['drift_m']) for w in j.get('worst_drift',[])[:2]])
P
done
