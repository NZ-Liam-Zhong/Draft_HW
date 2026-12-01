# f3pull.sh SID... : pull shipped twin/isaac + L1 ref into ~/rss/fixes/SID (skip if present); print L1 report head
cd ~/rss/fixes
for s in "$@"; do
  if [ ! -d $s/shipped/twin ]; then
    mkdir -p $s/shipped $s/l1_ref
    gcloud storage rsync -r -q gs://rss-frozen1000-sync/to_gcp/doability/$s/twin $s/shipped/twin >/dev/null 2>&1
    gcloud storage rsync -r -q gs://rss-frozen1000-sync/to_gcp/doability/$s/isaac $s/shipped/isaac >/dev/null 2>&1
    gcloud storage rsync -r -q gs://rss-frozen1000-sync/from_gcp/doability_level1/$s $s/l1_ref >/dev/null 2>&1
  fi
  echo "################ $s"; cat $s/l1_ref/doability/DOABILITY_L1.md 2>/dev/null | head -${N:-60}
done
