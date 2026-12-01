#!/bin/bash
# fx7c: rx_q.sh QUEUE (lines "SID NRUNS"; multi-lane, mkdir claim RXCLAIM.d) -- DECISION B rerun: export the cmp twin with
# pipe_rest (SuperDex shells: calibrated material + restShapeDefault by default), same env as the A/B (env_used.txt),
# production isaac_check, level1 on the saved goal NRUNS times (l1, l1r_1, l1r_2) -> cmp/<sid>/restx; marker RXDONE.
F=~/rss/fixes/f7c; R=~/rss/film_reexport
while read S N; do [ -z "$S" ] && continue
  C=$F/cmp/$S; [ -f $C/RXDONE ] && continue; mkdir $C/RXCLAIM.d 2>/dev/null || continue
  ( export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600
    eval export $(cat $C/env_used.txt)
    RB=""; if [ -n "$RSS_FR_REST_BEND" ]; then RB="--cloth-rest-bend $RSS_FR_REST_BEND"; elif [ "$(python3 $R/tools/bag_family.py $C/src/twin)" = yes ]; then RB="--cloth-rest-bend flat"; fi
    O=$C/restx; mkdir -p $O
    [ -f $O/isaac/scene.usda ] || (cd ~/rss/robosimstudio && PYTHONPATH=$F/pipe_rest:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1800 .venv/bin/python -m rss_isaac_export $C/src/twin --out $O/isaac --settle ${FR_SETTLE:-100} $RB > $O/export.log 2>&1)
    [ -f $O/isaac/isaac_check.json ] || timeout 1200 ~/rss/isaac/bin/python $F/pipe_rest/rss_isaac_export/isaac_check.py $O/isaac --gpu 0 > $O/check.log 2>&1
    for k in $(seq 1 ${N:-1}); do L=l1; [ $k -gt 1 ] && L=l1r_$((k-1))
      [ -f $C/goal/goal.json ] && [ ! -f $O/$L/level1_result.json ] && timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $O/isaac --twin $C/src/twin --goal $C/goal/goal.json --out $O/$L > $O/$L.log 2>&1
    done )
  date -u +%FT%TZ > $C/RXDONE; echo "RXDONE $S"
done < $1
echo LANE_DONE $1
