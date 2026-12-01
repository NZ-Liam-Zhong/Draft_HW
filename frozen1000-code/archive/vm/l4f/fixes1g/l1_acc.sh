#!/bin/bash
# fixer1d: standalone Level 1 of the pack goal on the ACCEPTED film bundle (bucket film_reexport/out)
cd ~/rss/fixes1c
while [ $# -gt 0 ]; do s=$1; run=$2; shift 2
  mkdir -p $s/acc_bundle; gcloud storage rsync -r -q gs://rss-frozen1000-sync/film_reexport/out/$s/isaac $s/acc_bundle/isaac
  OMNI_KIT_ACCEPT_EULA=YES /usr/bin/time -f "WALL %e" timeout 1200 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $PWD/$s/acc_bundle/isaac --twin $PWD/$s/twin --goal $PWD/$s/$run/goal.json --out $PWD/$s/$run/level1_acc > $s/$run/l1_acc.log 2>&1
  echo "L1ACC $s $(grep -o "DOAB_RESULT.\{0,140\}" $s/$run/l1_acc.log)"
done
echo L1ACC_ALL
