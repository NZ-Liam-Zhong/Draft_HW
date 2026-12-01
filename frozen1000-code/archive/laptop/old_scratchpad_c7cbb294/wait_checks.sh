while true; do
  left=0
  for spec in "rss-fix-l4 asia-southeast1-a" "rss-fix-l4b asia-southeast1-a" "rss-fix-l4d asia-southeast1-c" "rss-fix-l4e asia-southeast1-c" "rss-fix-l4f asia-southeast1-c"; do
    set -- $spec
    timeout 90 gcloud compute ssh $1 --project domino-514406 --zone $2 --command 'pgrep -f "[c]heck_l2op_starts" >/dev/null && echo R' 2>/dev/null | grep -q R && left=$((left+1))
  done
  [ $left -eq 0 ] && break
  sleep 120
done
echo all checks done
