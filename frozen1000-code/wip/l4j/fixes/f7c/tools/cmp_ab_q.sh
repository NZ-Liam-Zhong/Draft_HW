#!/bin/bash
# fx7c: cmp_ab_q.sh QUEUE (multi-lane, mkdir claim) -- same-twin, same-env A/B of the exporter. Per scene: fetch src twin, saved L1 goal and the shipped
# VERIFY.json; export with the private live film pipe (old_px) and the fx7c pipe (newx), both with the shipped export's env
# (RSS_SOFT_*, rest bend, FR_SETTLE); production isaac_check on both; level1 on both with the saved goal. -> cmp/<sid>/{old_px,newx}
F=~/rss/fixes/f7c; R=~/rss/film_reexport; B=gs://rss-frozen1000-sync
while read S; do [ -z "$S" ] && continue
  C=$F/cmp/$S; mkdir -p $C; [ -f $C/ABDONE ] && continue; mkdir $C/CLAIM.d 2>/dev/null || continue
  if [ ! -f $C/src/twin/scene.py ]; then mkdir -p $C/src; gsutil -q -m cp -r $B/film_reexport/src/$S/twin $C/src/ > $C/fetch.log 2>&1
    for j in $C/src/twin/assets/*.json; do [ -f "$j" ] && grep -q '/twins/' "$j" && sed -i -E "s#\"/[^\"]*/twins/[^/\"]*/#\"$C/src/twin/#g" "$j"; done; fi
  [ -f $C/goal/goal.json ] || { mkdir -p $C/goal; gsutil -q -m cp -r "$B/from_gcp/doability_level1/$S/doability/*" $C/goal/ >> $C/fetch.log 2>&1; }
  [ -f $C/VERIFY.shipped.json ] || gsutil -q cp $B/film_reexport/out/$S/VERIFY.json $C/VERIFY.shipped.json >> $C/fetch.log 2>&1
  ENVS=$(python3 -c "
import json,shlex
try: e=json.load(open('$C/VERIFY.shipped.json'))['export_settings']['env']
except Exception: e={}
print(' '.join(f'{k}={shlex.quote(str(v))}' for k,v in e.items() if k.startswith('RSS_SOFT') or k in ('RSS_FR_REST_BEND','FR_SETTLE')))")
  echo "$ENVS" > $C/env_used.txt
  ( export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600
    eval export $ENVS
    RB=""; if [ -n "$RSS_FR_REST_BEND" ]; then RB="--cloth-rest-bend $RSS_FR_REST_BEND"; elif [ "$(python3 $R/tools/bag_family.py $C/src/twin)" = yes ]; then RB="--cloth-rest-bend flat"; fi
    for V in old_px newx; do P=pipe_old; [ $V = newx ] && P=pipe_new; O=$C/$V; mkdir -p $O
      [ -f $O/isaac/scene.usda ] || (cd ~/rss/robosimstudio && PYTHONPATH=$F/$P:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1800 .venv/bin/python -m rss_isaac_export $C/src/twin --out $O/isaac --settle ${FR_SETTLE:-100} $RB > $O/export.log 2>&1)
      [ -f $O/isaac/isaac_check.json ] || timeout 1200 ~/rss/isaac/bin/python $F/$P/rss_isaac_export/isaac_check.py $O/isaac --gpu 0 > $O/check.log 2>&1
      [ -f $C/goal/goal.json ] && [ ! -f $O/l1/level1_result.json ] && timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $O/isaac --twin $C/src/twin --goal $C/goal/goal.json --out $O/l1 > $O/l1.log 2>&1
    done )
  date -u +%FT%TZ > $C/ABDONE; echo "ABDONE $S"
done < $1
echo LANE_DONE $1
