#!/bin/bash
# per VM: cap, other Isaac sessions, level2gap jobs, waiting wrappers, GPU util, last worker line
for vm in rss-fix-l4:asia-southeast1-a rss-fix-l4b:asia-southeast1-a rss-fix-l4d:asia-southeast1-c rss-fix-l4e:asia-southeast1-c rss-fix-l4f:asia-southeast1-c rss-fix-l4h:asia-southeast1-c rss-fix-l4i:asia-southeast1-c rss-fix-l4j:asia-southeast1-c; do
  n=${vm%%:*}; z=${vm##*:}
  r=$(timeout 60 gcloud compute ssh $n --project domino-514406 --zone $z --command 'c=$( [ $(nproc) -le 16 ] && echo 4 || echo 8 ); o=$(ps -eo args | grep "isaac/bin/python.real" | grep -v grep | grep -vc level2gap); g=$(pgrep -fc "^\S*python\S* \S*isaac_doab/level2gap/run_gap\.py "); w=$(ps -eo args | grep -E "^(/usr)?(/bin/)?bash /[^ ]+/rss/isaac/bin/python [^ ]" | grep -v level2gap | grep -vc "grep -E"); u=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits); echo "cap=$c other=$o gap=$g wait=$w gpu=$u last=$(tail -1 ~/rss/doab_level2gap/fleet_run_$(hostname).log 2>/dev/null | cut -c1-90)"' 2>/dev/null | tail -1)
  echo "$n $r"
done
echo "done=$(gcloud storage ls gs://rss-frozen1000-sync/level2gap/done/ 2>/dev/null | wc -l) graphs=$(gcloud storage ls 'gs://rss-frozen1000-sync/level2gap/graphs/*/workflow.json' 2>/dev/null | wc -l) jobs=2381"
