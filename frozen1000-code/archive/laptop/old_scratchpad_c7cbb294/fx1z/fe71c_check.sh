#!/bin/bash
# fe71c_check.sh: repeat isaac_check on copies of the 019fe71c old / new2 bundles (snack_packet drop: flaky or real?)
export OMNI_KIT_ACCEPT_EULA=YES; C=~/rss/fixes/f1j/cmp2/openaoe__raw_019fe71c-d6fc-4148-98ae-1f582975c3eb_seg_1__t0021; D=~/rss/fixes/f1z/fe71c
for r in new2_a new2_b old_a new2_c old_b; do v=${r%_*}; rm -rf $D/$r; mkdir -p $D; cp -r $C/$v/staged/isaac $D/$r
  timeout 1200 nice -n 5 ~/rss/isaac/bin/python ~/rss/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py $D/$r --gpu 0 > $D/$r.log 2>&1
  python3 -c "import json,sys;d=json.load(open(sys.argv[1]));print(sys.argv[2],d['ok'],[(x['prim'].split('/')[-1],x['max_point_motion_m']) for x in d['deformables'] if x['max_point_motion_m']>0.02])" $D/$r/isaac_check.json $r
done; echo FEDONE
