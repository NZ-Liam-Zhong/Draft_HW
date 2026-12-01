#!/bin/bash
# fixer1g: standalone Level 1 of a pack goal on a given bucket bundle (GX011440 isaac_startpack)
cd ~/rss/fixes1x; s=$1; run=$2; src=$3; tw=${4:-twin}
rm -rf $s/acc_bundle; mkdir -p $s/acc_bundle; gcloud storage rsync -r -q $src $s/acc_bundle/isaac
echo "BUNDLE_MD5 $(md5sum $s/acc_bundle/isaac/scene.usda)"
OMNI_KIT_ACCEPT_EULA=YES /usr/bin/time -f "WALL %e" timeout 1200 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $PWD/$s/acc_bundle/isaac --twin $PWD/$s/$tw --goal $PWD/$s/$run/goal.json --out $PWD/$s/$run/level1_acc > $s/$run/l1_acc.log 2>&1
echo "L1ACC $s $(grep -o "DOAB_RESULT.\{0,200\}" $s/$run/l1_acc.log)"
echo L1ACC_SP_DONE
