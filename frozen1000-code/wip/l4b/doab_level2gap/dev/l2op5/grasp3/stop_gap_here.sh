#!/bin/bash
# stop_gap_here.sh: stop level2gap on this VM (coordinator: l4i slots reserved for run_suite). Kills the worker and its
# run_gap jobs (and their level2.py children), then deletes their claims so other gap VMs re-take those ops.
B=gs://rss-frozen1000-sync/level2gap
for p in $(pgrep -f '^\S*python\S* \S*isaac_doab/level2gap/batch_gap\.py run'); do kill $p; done
keys=$(pgrep -af '^\S*python\S* \S*isaac_doab/level2gap/run_gap\.py ' | awk '{print $4"__g"$5}')
for p in $(pgrep -f '^\S*python\S* \S*isaac_doab/level2gap/run_gap\.py '); do pkill -TERM -P $p; kill $p; done
sleep 5
for p in $(pgrep -f 'level2\.py --bundle /home/test/rss/doab_level2gap/'); do kill $p; done
for k in $keys; do gcloud storage rm -q $B/claims/$k >/dev/null 2>&1 && echo "released $k"; done
echo "left: worker=$(pgrep -fc 'isaac_doab/level2gap/batch_gap\.py run') run_gap=$(pgrep -fc '^\S*python\S* \S*isaac_doab/level2gap/run_gap\.py ') l2=$(pgrep -fc 'level2\.py --bundle /home/test/rss/doab_level2gap/')"
