#!/bin/bash
# fx7c comparison lane: cmp_lane.sh LIST  -- per scene: fetch src twin + saved L1 goal; export with the live film pipe
# (old, private copy of 6927dc60) and the fx7c patched pipe (new) from the SAME twin/library; production isaac_check on both;
# level1 on both with the scene's saved goal. Results ~/rss/fixes/f7c/cmp/<sid>/{old,new}. Dev only, never touches out/ or gs.
F=~/rss/fixes/f7c; R=~/rss/film_reexport; B=gs://rss-frozen1000-sync
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600
while read S; do [ -z "$S" ] && continue
  C=$F/cmp/$S; mkdir -p $C; [ -f $C/DONE ] && continue
  if [ ! -f $C/src/twin/scene.py ]; then mkdir -p $C/src; gsutil -q -m cp -r $B/film_reexport/src/$S/twin $C/src/ > $C/fetch.log 2>&1
    for j in $C/src/twin/assets/*.json; do [ -f "$j" ] && grep -q '/twins/' "$j" && sed -i -E "s#\"/[^\"]*/twins/[^/\"]*/#\"$C/src/twin/#g" "$j"; done
    mkdir -p $C/goal; gsutil -q -m cp -r "$B/from_gcp/doability_level1/$S/doability/*" $C/goal/ >> $C/fetch.log 2>&1; fi
  RB=""; [ "$(python3 $R/tools/bag_family.py $C/src/twin)" = yes ] && RB="--cloth-rest-bend flat"
  # old = the SHIPPED live-pipe film bundle (film_reexport/out, what the scene has now) unless a private re-export exists
  if [ ! -f $C/old/isaac/scene.usda ]; then mkdir -p $C/old
    if [ -f $R/out/$S/isaac/scene.usda ]; then cp -r $R/out/$S/isaac $C/old/isaac; else gsutil -q -m cp -r $B/film_reexport/out/$S/isaac $C/old/ > $C/old/fetch.log 2>&1; fi
    echo shipped > $C/old/SOURCE; fi
  for V in old new; do O=$C/$V; mkdir -p $O
    if [ ! -f $O/isaac/scene.usda ]; then
      (cd ~/rss/robosimstudio && PYTHONPATH=$F/pipe_$V:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1500 .venv/bin/python -m rss_isaac_export $C/src/twin --out $O/isaac --settle 100 $RB > $O/export.log 2>&1 || \
       PYTHONPATH=$F/pipe_$V:$R/tools/hooks:$HOME/rss/robosimstudio timeout 2400 .venv/bin/python -m rss_isaac_export $C/src/twin --out $O/isaac --settle 0 $RB > $O/export0.log 2>&1); fi
    [ -f $O/isaac/isaac_check.json ] || timeout 1200 ~/rss/isaac/bin/python $F/pipe_$V/rss_isaac_export/isaac_check.py $O/isaac --gpu 0 > $O/check.log 2>&1
    if [ -f $C/goal/goal.json ] && [ ! -f $O/l1/level1_result.json ]; then
      timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $O/isaac --twin $C/src/twin --goal $C/goal/goal.json --out $O/l1 > $O/l1.log 2>&1; fi
  done
  date -u +%FT%TZ > $C/DONE; echo "CMPDONE $S"
done < $1
echo LANE_DONE $1
