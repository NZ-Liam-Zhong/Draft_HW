#!/bin/bash
# exp.sh <sid> <twin_dir(rel to runs/sid)> <out_dir(rel)>: export with the film-reexport (patched) exporter, same per-scene rules as fr_one.sh
S=$1; D=~/rss/agents/tri2/runs/$S; TW=$D/$2; OUT=$D/$3; R=${FRR:-~/rss/film_reexport}; T=$R/tools
mkdir -p $OUT.log; rm -rf $OUT
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
while IFS=$'\t' read -r _s _kv _why; do [ "$_s" = "$S" ] && for _x in $_kv; do export "$_x"; done; done < $T/per_scene_overrides.tsv 2>/dev/null
if [ -z "$RSS_FR_REST_BEND" ] && [ "$(python3 $T/bag_family.py $TW)" = yes ]; then export RSS_FR_REST_BEND=flat; fi
env | grep -E "^RSS_" > $OUT.log/env.txt
cd ~/rss/robosimstudio
PYTHONPATH=${PIPE:-$R/pipe}:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1500 nice -n 5 .venv/bin/python -m rss_isaac_export $TW --out $OUT --settle ${SETTLE:-100} ${RSS_FR_REST_BEND:+--cloth-rest-bend $RSS_FR_REST_BEND} > $OUT.log/export.log 2>&1; echo $? > $OUT.log/export.exit
[ -d $D/isaac/textures ] && [ ! -e $OUT/textures ] && ln -s ../isaac/textures $OUT/textures
timeout 1200 ~/rss/isaac/bin/python $R/pipe/rss_isaac_export/isaac_check.py $OUT --gpu 0 > $OUT.log/isaac_check.log 2>&1; echo $? > $OUT.log/isaac_check.exit
echo DONE > $OUT.log/done
