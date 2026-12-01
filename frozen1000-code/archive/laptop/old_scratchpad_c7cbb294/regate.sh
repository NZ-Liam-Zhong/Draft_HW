#!/bin/bash
# Re-export the pilot twins with the current exporter and rerun the three gates.
R=~/rss; PY=$R/robosimstudio/.venv/bin/python; ISAAC=$R/isaac/bin/python
export PYTHONPATH=$R/rss_real2sim_pipeline OMNI_KIT_ACCEPT_EULA=YES CUDA_VISIBLE_DEVICES=${GPU:-0}
for t in $R/robosimstudio/examples/live/twins/caryx__EM1-0*; do n=$(basename $t); out=$R/results/$n/isaac; rm -rf $out; mkdir -p $out
  ( cd $R/robosimstudio && timeout 900 $PY -m rss_isaac_export $t --out $out ) > $out/../regate_export.log 2>&1; e=$?
  ( cd $R/robosimstudio && timeout 600 $PY -m rss_isaac_export.roundtrip $out ) > $out/../regate_roundtrip.log 2>&1; r=$?
  timeout 900 $ISAAC $R/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py $out --gpu 0 > $out/../regate_isaac.log 2>&1; i=$?
  $PY - $out $n $e $r $i <<'P'
import json,sys
out,n,e,r,i=sys.argv[1:]
def g(f,k):
    try: return json.load(open(f"{out}/{f}")).get(k)
    except Exception: return None
c=json.load(open(f"{out}/manifest.json"))["counts"] if e in ("0","1") else {}
print(f"{n:30s} export {e} static_bodies {c.get('static_bodies',0)} | roundtrip exit {r} ok {g('roundtrip.json','ok')} | isaac exit {i} ok {g('isaac_check.json','ok')} drift {g('isaac_check.json','max_rest_drift_m')}")
P
  [ "$r" != "0" ] && tail -2 $out/../regate_roundtrip.log | sed 's/^/      roundtrip: /'
done
echo REGATE_DONE
