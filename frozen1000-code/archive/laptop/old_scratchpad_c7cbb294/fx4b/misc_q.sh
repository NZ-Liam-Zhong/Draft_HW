# fixer4b misc re-runs on l4m with the current deployed evaluator (pose map allowed to build), one Isaac job at a time
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1; mkdir -p ~/rss/fixes/fx4b_misc; cd ~/rss/fixes
md5sum ~/rss/isaac_doab/level1.py ~/rss/isaac_doab/doab_eval.py ~/rss/isaac_doab/twin_info.py
for S in egoinfinity__GX011164_34ae243a564a openaoe__raw_019fee26-b847-4419-93aa-bc1a5e030cc4_seg_1__t0138 openaoe__raw_162253_seg_23; do
  if [ ! -d $S/shipped ]; then mkdir -p $S/shipped $S/ref
    gcloud storage rsync -r -q gs://rss-frozen1000-sync/to_gcp/doability/$S/twin $S/shipped/twin
    gcloud storage rsync -r -q gs://rss-frozen1000-sync/to_gcp/doability/$S/isaac $S/shipped/isaac
    gcloud storage rsync -r -q -x ".*level1.*/.*|.*start/.*" gs://rss-frozen1000-sync/from_gcp/doability_level1/$S/doability $S/ref/doability; fi
  mkdir -p $S/fx4b
  for G in $S/ref/doability/goal*.json; do n=$(basename $G .json)
    timeout 2400 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $S/shipped/isaac --twin $S/shipped/twin --goal $G --out $S/fx4b/rerun_$n > $S/fx4b/rerun_$n.log 2>&1
    echo "L1 $S $n rc=$?"; done
  timeout 2400 ~/rss/isaac/bin/python ~/rss/isaac_doab/measure_start.py --bundle $S/shipped/isaac --twin $S/shipped/twin --out $S/fx4b/rerun_start > $S/fx4b/rerun_start.log 2>&1; echo "START $S rc=$?"
done; echo QDONE
