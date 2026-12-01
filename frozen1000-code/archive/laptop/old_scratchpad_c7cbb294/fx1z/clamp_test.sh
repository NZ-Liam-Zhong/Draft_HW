#!/bin/bash
# clamp_test.sh: 6b's case. GX011116 exported at --settle 0 by the screw candidate (proto2) and by proto_clamp, then the Newton
# roundtrip rest check: before = rest_ok false (fingers thrown 24.8 mm), after = ok.
sid=egoinfinity__GX011116_745262965fe7; D=~/rss/fixes/f1z/clamp_test; mkdir -p $D; cd $D
[ -d twin ] || gcloud storage cp -r gs://rss-frozen1000-sync/to_gcp/doability/$sid/twin . > pull.log 2>&1
for v in proto2:$HOME/rss/fixes/f1r/proto2 clamp:$HOME/rss/fixes/f1z/proto_clamp; do n=${v%%:*}; P=${v#*:}; rm -rf $D/$n; cd $P
  ROBOSIMSTUDIO_ASSETS=$HOME/rss/robosimstudio/assets PYTHONPATH=$P:$HOME/rss/rss_real2sim_pipeline:$HOME/rss/robosimstudio timeout 2400 nice -n 5 ~/rss/robosimstudio/.venv/bin/python -m rss_isaac_export $D/twin --out $D/$n --settle 0 > $D/$n.export.log 2>&1
  PYTHONPATH=$P:$HOME/rss/rss_real2sim_pipeline:$HOME/rss/robosimstudio timeout 1500 nice -n 5 ~/rss/robosimstudio/.venv/bin/python -m rss_isaac_export.roundtrip $D/$n > $D/$n.rt.log 2>&1
  echo "$n $(python3 -c "import json,sys;j=json.load(open(sys.argv[1]));print('ok',j.get('ok'),'rest_ok',j.get('rest_ok'),'max_rest_drift',j.get('max_rest_drift_m') or j.get('max_rest_drift'))" $D/$n/roundtrip.json 2>&1 | tail -1)"
done; echo CTDONE
