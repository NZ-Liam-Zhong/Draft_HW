#!/bin/bash
# regression for the level2.py articulation-root pose fix (7e9efb06): ops that pass strict on the fleet
while pgrep -f "artfix/run.sh|artfix/root/.*g11" >/dev/null; do sleep 20; done
B=gs://rss-frozen1000-sync/level2gap
for J in "egoinfinity__d40ab1d18fd045e2ac0ba1a564e4dc43 14" "egoinfinity__16a5a5c9-9ca8-48b0-b596-b709df7b04e1_9def210fcdb1 2" "egoinfinity__07720ed1360a4010bab1ce9783ae6c6d 42"; do
 set -- $J; G=/home/test/rss/doab_level2gap/dev/artfix/graphs/$1; mkdir -p $G; gcloud storage rsync -q $B/graphs/$1 $G >/dev/null 2>&1
 LEVEL2GAP_HARNESS=/home/test/rss/isaac_doab/level2_dev_artfix/level2.py LEVEL2GAP_ROOT=/home/test/rss/doab_level2gap/dev/artfix/root ~/rss/robosimstudio/.venv/bin/python ~/rss/isaac_doab/level2gap/run_gap.py $1 $2 --graph $G --repeats 1 > /home/test/rss/doab_level2gap/dev/artfix/r_$1_g$2.log 2>&1
 echo "ARTREG $1 g$2 $(tail -1 /home/test/rss/doab_level2gap/dev/artfix/r_$1_g$2.log | cut -c1-250)" >> /home/test/rss/doab_level2gap/dev/artfix/reg.out
done
echo ARTREGDONE >> /home/test/rss/doab_level2gap/dev/artfix/reg.out
