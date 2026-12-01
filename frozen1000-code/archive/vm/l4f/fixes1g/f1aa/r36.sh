#!/bin/bash
# fixer1aa: GX011136 standalone L1 (twin_l2: bagged-folded state at Level 2, user decision 2026-11-14) on the freshly synced accepted bundle
S=~/rss/fixes1g/egoinfinity__GX011136_48ba5de1c9ed; o=${1:?run}; [ -e "$S/$o" ] && { echo "EXISTS $o"; exit 2; }
mkdir -p $S/acc_bundle/isaac; gcloud storage rsync -r -q --delete-unmatched-destination-objects gs://rss-frozen1000-sync/film_reexport/out/egoinfinity__GX011136_48ba5de1c9ed/isaac $S/acc_bundle/isaac
echo "BUNDLE $(md5sum $S/acc_bundle/isaac/scene.usda | cut -c1-8) eval $(md5sum ~/rss/isaac_doab/doab_eval.py | cut -c1-8) l1 $(md5sum ~/rss/isaac_doab/level1.py | cut -c1-8)"
mkdir -p $S/$o; OMNI_KIT_ACCEPT_EULA=YES timeout 1200 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $S/acc_bundle/isaac --twin $S/twin_l2 --goal $S/g1aa/goal.json --out $S/$o/level1 > $S/$o/l1.log 2>&1
echo "L1 $(grep -o "DOAB_RESULT.\{0,700\}" $S/$o/l1.log)"; echo R36_DONE
