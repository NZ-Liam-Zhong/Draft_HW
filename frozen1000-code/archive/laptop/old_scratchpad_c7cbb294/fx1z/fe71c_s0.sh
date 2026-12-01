#!/bin/bash
# fe71c_reexp.sh: 2 fresh exports per exporter (deployed vs candidate proto2) of 019fe71c -> snack_packet extent + isaac_check
export OMNI_KIT_ACCEPT_EULA=YES; sid=openaoe__raw_019fe71c-d6fc-4148-98ae-1f582975c3eb_seg_1__t0021
TW=~/rss/fixes/f1j/cmp2/$sid/old/staged/twin; D=~/rss/fixes/f1z/fe71c_s0; mkdir -p $D; P=~/rss/fixes/f1r/proto2
until grep -q RXDONE ~/rss/fixes/f1z/fe71c_reexp.out; do sleep 30; done
for r in old_1 new_1 old_2 new_2; do rm -rf $D/$r
  if [ ${r%_*} = new ]; then cd $P; PP=$P:$HOME/rss/rss_real2sim_pipeline:$HOME/rss/robosimstudio; else cd ~/rss/rss_real2sim_pipeline; PP=$HOME/rss/rss_real2sim_pipeline:$HOME/rss/robosimstudio; fi
  ROBOSIMSTUDIO_ASSETS=$HOME/rss/robosimstudio/assets PYTHONPATH=$PP timeout 2400 nice -n 5 ~/rss/robosimstudio/.venv/bin/python -m rss_isaac_export $TW --out $D/$r --settle 0 > $D/$r.export.log 2>&1
  ext=$(grep -A12 'def Mesh "snack_packet"' $D/$r/scene.usda | grep extent | sed 's/.*= //')
  md=$(md5sum < $(python3 -c "import rss_isaac_export.usd_export as u;print(u.__file__)" 2>/dev/null || echo /dev/null) | cut -c1-8)
  timeout 1200 nice -n 5 ~/rss/isaac/bin/python ~/rss/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py $D/$r --gpu 0 > $D/$r.check.log 2>&1
  ok=$(python3 -c "import json,sys;d=json.load(open(sys.argv[1]));print(d['ok'],[(x['prim'].split('/')[-1],x['max_point_motion_m']) for x in d['deformables'] if x['max_point_motion_m']>0.05])" $D/$r/isaac_check.json 2>&1 | tail -1)
  echo "$r exporter=$(grep -m1 -o 'usd_export[^ ]*' $D/$r.export.log | head -1) extent=$ext check=$ok"
done; echo S0DONE
