#!/bin/bash
# cmp_one.sh <sid>: exporter selfCollision comparison. fp_base = live c3dacc18 + film soft_contact.patch; fp_new = + selfcoll.
# per variant: export (fleet rules: per_scene_overrides, bag-family flat rest bend) -> isaac_check -> L1 (L1 agent goal)
S=$1; D=~/rss/agents/tri2/runs/$S; G=gs://rss-frozen1000-sync; R=~/rss/film_reexport; T=$R/tools; TK=~/rss/agents/tri2/tk_live
mkdir -p $D/cmp; cd $D
[ -f twin/scene.py ] || gsutil -m -q cp -r $G/to_gcp/doability/$S/twin . 2>/dev/null
[ -d isaac/textures ] || { mkdir -p isaac; gsutil -m -q cp -r $G/to_gcp/doability/$S/isaac/textures isaac/ 2>/dev/null; }
[ -f cmp/goal.json ] || gsutil -q cp $G/from_gcp/doability_level1/$S/doability/goal.json cmp/goal.json
TW=${CMP_TWIN:-$D/twin}; case $S in *04e8f42b*) TW=$D/twin_fix;; esac
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=2400 DOAB_POSE_MAP_RETRY_TIMEOUT_S=2400
while IFS=$'\t' read -r _s _kv _why; do [ "$_s" = "$S" ] && for _x in $_kv; do export "$_x"; done; done < $T/per_scene_overrides.tsv 2>/dev/null
if [ -z "$RSS_FR_REST_BEND" ] && [ "$(python3 $T/bag_family.py $TW)" = yes ]; then export RSS_FR_REST_BEND=flat; fi
for V in base new; do
  O=$D/cmp/$V; L=$D/cmp/$V.log; mkdir -p $L; [ -f $L/done ] && continue; rm -rf $O
  env | grep -E "^RSS_" > $L/env.txt
  (cd ~/rss/robosimstudio && PYTHONPATH=$TK/fp_$V:$T/hooks:$HOME/rss/robosimstudio timeout 2400 nice -n 5 .venv/bin/python -m rss_isaac_export $TW --out $O --settle 100 ${RSS_FR_REST_BEND:+--cloth-rest-bend $RSS_FR_REST_BEND} > $L/export.log 2>&1); echo $? > $L/export.exit
  [ -d $D/isaac/textures ] && [ ! -e $O/textures ] && ln -s ../../isaac/textures $O/textures
  timeout 1200 ~/rss/isaac/bin/python $TK/fp_$V/rss_isaac_export/isaac_check.py $O --gpu 0 > $L/isaac_check.log 2>&1; echo $? > $L/isaac_check.exit
  timeout 2700 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $O --twin $TW --goal $D/cmp/goal.json --out $D/cmp/l1_$V > $L/l1.log 2>&1; echo $? > $L/l1.exit
  echo DONE > $L/done
done
