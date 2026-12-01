#!/bin/bash
# fx7c: ab2.sh SID... -- repeat A/B on the cmp_ab bundles (old_px vs newx, same twin, shipped env already baked in export):
# level1 x2 more each (l1r_1, l1r_2) on the saved goal; with cmp_ab's l1 that gives 3 runs per side.
F=~/rss/fixes/f7c
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 DOAB_POSE_MAP_TIMEOUT_S=600
for S in "$@"; do C=$F/cmp/$S
  ( eval export $(cat $C/env_used.txt)
  for k in 1 2; do for V in old_px newx; do O=$C/$V/l1r_$k
    [ -f $O/level1_result.json ] || timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $C/$V/isaac --twin $C/src/twin --goal $C/goal/goal.json --out $O > $O.log 2>&1
  done; done )
  python3 $F/tools/l1sum.py $C/old_px/l1/level1_result.json $C/old_px/l1r_*/level1_result.json $C/newx/l1/level1_result.json $C/newx/l1r_*/level1_result.json | sed "s/^/AB2 $S /" | cut -c1-400
done
echo AB2_DONE
