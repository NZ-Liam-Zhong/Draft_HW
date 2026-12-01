#!/bin/bash
# fx7c: ab.sh SID... -- same-twin A/B: private live-pipe re-export (old_px) vs the new export; level1 x3 each on the saved goal
F=~/rss/fixes/f7c; R=~/rss/film_reexport
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600
for S in "$@"; do C=$F/cmp/$S
  RB=""; [ "$(python3 $R/tools/bag_family.py $C/src/twin)" = yes ] && RB="--cloth-rest-bend flat"
  [ -f $C/old_px/isaac/scene.usda ] || (mkdir -p $C/old_px; cd ~/rss/robosimstudio && PYTHONPATH=$F/pipe_old:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1500 .venv/bin/python -m rss_isaac_export $C/src/twin --out $C/old_px/isaac --settle 100 $RB > $C/old_px/export.log 2>&1)
  for V in old_px new; do for k in 1 2 3; do O=$C/$V/l1ab_$k
    [ -f $O/level1_result.json ] || timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $C/$V/isaac --twin $C/src/twin --goal $C/goal/goal.json --out $O > $O.log 2>&1
  done; done
  python3 $F/tools/l1sum.py $C/old_px/l1ab_*/level1_result.json $C/new/l1ab_*/level1_result.json | sed "s/^/AB $S /" | cut -c1-400
done
echo AB_DONE
