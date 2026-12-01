#!/bin/bash
# z140_loose.sh: L1 on the f1z_now / f1z_new bundles with goal mechanisms screw_*_joint=loose (goal sets none)
S=openaoe__raw_019ff39f-d699-4ded-93ef-5abe8925c213_seg_1; SR=~/rss/film_reexport/src; [ -d $SR/$S ] || SR=~/drift_inv/src
TW=$SR/$S/twin; [ -d $SR/$S/fixed_twin ] && TW=$SR/$S/fixed_twin
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 DOAB_POSE_MAP_TIMEOUT_S=600
D=~/rss/fixes/f1z/f39f; mkdir -p $D
python3 - $SR/$S/goal.json $D/goal_loose.json <<'P'
import json,sys; g=json.load(open(sys.argv[1])); g["mechanisms"]={"screw_01":"loose","screw_02":"loose","screw_03":"seated","screw_04":"seated","screw_05":"seated","screw_06":"seated"}; json.dump(g,open(sys.argv[2],"w"))
P
cp -r $SR/$S/goal_assets $D/ 2>/dev/null
for c in f1z_now f1z_new; do
  timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle ~/drift_inv/runs/$S/$c/isaac --twin $TW --goal $D/goal_loose.json --out $D/l1_$c > $D/l1_$c.log 2>&1
  echo "$c $(python3 ~/rss/film_reexport/tools/l1_summary.py $D/l1_$c/level1_result.json ~/drift_inv/runs/$S/$c/isaac/isaac_check.json $c 2>&1 | tail -1 | cut -c1-300)"
done; echo F39FDONE
