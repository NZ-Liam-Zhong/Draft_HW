cd /tmp/v3e_stage; GS=gs://rss-frozen1000-sync; mkdir -p pc
gcloud storage cp $GS/scratch/coordinator/release_scene_md5.tsv rel.tsv 2>/dev/null
: > pc.tsv
for sid in $(cat nobundle_sids.txt); do
  want=$(grep "^$sid	" rel.tsv | tail -1 | cut -f2); src=NONE; have=
  for p in to_gcp/doability to_gcp/e_triage; do
    if gcloud storage cp $GS/$p/$sid/scene.usda pc/s.usda >/dev/null 2>&1; then h=$(md5sum pc/s.usda|cut -d' ' -f1); if [ "$h" = "$want" ]; then src=$p; have=$h; break; fi; have="$have|$p:$h"; fi
  done
  doab=$(gcloud storage ls $GS/to_gcp/doability/$sid/doab/ 2>/dev/null | wc -l)
  v3=$(gcloud storage ls $GS/scratch/rewrite_v3/v3/$sid/task.json 2>/dev/null | wc -l)
  echo "$sid	$want	$src	$have	doab=$doab	v3=$v3" >> pc.tsv
done
