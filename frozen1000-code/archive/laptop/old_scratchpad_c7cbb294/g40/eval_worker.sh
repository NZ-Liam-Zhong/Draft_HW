#!/bin/bash
# eval_worker.sh <jobs.tsv> <k>: pull the listed eval scenes, Isaac RTX render (isaac_render.py), upload PNGs.
J=$1; K=$2; LOG=~/g40/logs/eval_w$K.log; mkdir -p ~/g40/logs ~/g40/out/eval ~/g40/eval
export OMNI_KIT_ACCEPT_EULA=YES PYTHONFAULTHANDLER=1
for s in $(cut -f2 $J | sed 's/__relit$//' | sort -u); do
  [ -f ~/g40/eval/$s/scene.usda ] || mkdir -p ~/g40/eval/$s && gsutil -q -m rsync -r gs://rss-frozen1000-sync/gallery_src/$s ~/g40/eval/$s >> $LOG 2>&1
done
timeout 7200 ~/rss/isaac/bin/python.real ~/g40/isaac_render.py $J ~/g40/out/eval > ~/g40/logs/eval_w$K.out 2>&1
gsutil -q -m cp ~/g40/out/eval/*.png gs://rss-frozen1000-sync/gallery_out/eval/ >> $LOG 2>&1
echo "$(date -u +%FT%TZ) WORKER_DONE $K" >> $LOG
