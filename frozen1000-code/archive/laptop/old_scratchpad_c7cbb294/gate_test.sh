#!/bin/bash
# Export each test twin on the GPU host, then run the three gates (validate, Newton round trip, Isaac PhysX).
R=/root/autodl-fs/rss; L=/root/autodl-tmp/rss
PY=$L/robosimstudio/.venv/bin/python; ISAAC=/root/autodl-tmp/isaac/bin/python
export PYTHONPATH=$R/rss_real2sim_pipeline OMNI_KIT_ACCEPT_EULA=YES CUDA_VISIBLE_DEVICES=${GPU:-0}
for t in $R/test_twins/*/; do n=$(basename $t); out=$R/test_exports/$n; mkdir -p $out
  echo "=== $n"
  ( cd $L/robosimstudio && timeout 900 $PY -m rss_isaac_export $t --out $out ) > $out/export.log 2>&1; echo "export exit $?"
  ( cd $L/robosimstudio && timeout 600 $PY -m rss_isaac_export.roundtrip $out ) > $out/roundtrip.log 2>&1; echo "roundtrip exit $?"
  s=$(date +%s); timeout 900 $ISAAC $R/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py $out --gpu 0 > $out/isaac.log 2>&1; echo "isaac exit $? ($(( $(date +%s)-s )) s)"
  python3 -c "
import json,sys
for f in ('validation.json','roundtrip.json','isaac_check.json'):
    try: d=json.load(open(sys.argv[1]+'/'+f))
    except Exception as e: print(' ',f,'missing'); continue
    keep={k:d.get(k) for k in ('ok','max_pose_error_m','max_start_pose_error_m','max_rest_drift_m','rigid_bodies_in_stage','rigid_bodies_parsed_by_physx','error') if k in d}
    print(' ',f,keep)
" $out
done
echo GATES_DONE
