#!/bin/bash
# fixer_export.sh <sid> [twin dir]: film-pipeline export (flat rest bend, current patched pipe) for fixer 1b ->
# gs://.../film_reexport/fixer1b/<sid>/{isaac,l1,summary.txt}. Uses variant_l1.sh (export + isaac_check + saved-goal L1).
S=$1; R=~/rss/film_reexport; B=gs://rss-frozen1000-sync/film_reexport
export DOAB_POSE_MAP_TIMEOUT_S=600
SRC=$R/src/$S; mkdir -p $SRC; rm -rf $SRC/fixed_twin; NOTE="film src twin"
[ -f $SRC/twin/scene.py ] || gsutil -q -m cp -r $B/src/$S/isaac $B/src/$S/twin $SRC/ 2>/dev/null
if [ -n "$2" ]; then cp -rL "$2" $SRC/fixed_twin; NOTE="custom twin $2 ($(readlink -f $2))"
elif gsutil -q stat gs://rss-frozen1000-sync/fixes_staged/$S/ACCEPTED 2>/dev/null; then
  cp -r $SRC/twin/. $SRC/fixed_twin/ 2>/dev/null || mkdir -p $SRC/fixed_twin
  gsutil -q -m cp -r "gs://rss-frozen1000-sync/fixes_staged/$S/staged_twin/*" $SRC/fixed_twin/
  NOTE="film src twin + fixes_staged/$S/staged_twin (ACCEPTED $(gsutil ls -l gs://rss-frozen1000-sync/fixes_staged/$S/ACCEPTED | awk 'NR==1{print $2}'))"
fi
mkdir -p $R/variants; bash $R/tools/variant_l1.sh $S fixer1b_flat film --cloth-rest-bend flat > $R/variants/$S.fixer1b.txt 2>&1
D=$R/variants/$S/fixer1b_flat
{ echo "scene $S  pipe $(md5sum $R/pipe/rss_isaac_export/usd_export.py | cut -c1-8) (shared $(md5sum ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py | cut -c1-8))  doab_eval $(md5sum ~/rss/isaac_doab/doab_eval.py | cut -c1-8)  rest bend: flat  $(date -u +%FT%TZ)"
  echo "twin: $NOTE"
  tail -3 $R/variants/$S.fixer1b.txt; } > $D/summary.txt
gsutil -q -m rm -r $B/${FX_DEST:-fixer1b}/$S/ 2>/dev/null
gsutil -q -m cp -r $D/isaac $D/l1 $D/summary.txt $B/${FX_DEST:-fixer1b}/$S/ && echo "UPLOADED $S"; cat $D/summary.txt
