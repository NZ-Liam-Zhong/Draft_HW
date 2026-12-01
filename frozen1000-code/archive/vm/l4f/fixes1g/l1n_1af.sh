#!/bin/bash
# fixer1n: standalone Level 1 on the ACCEPTED bundle: l1n.sh SID GOALJSON TWINDIR OUTDIR (all relative to SID; bundle = SID/acc_bundle/isaac)
cd ~/rss/fixes1g; s=$1; g=$2; tw=$3; o=$4
mkdir -p $s/$o
[ "$tw" = twin_l2 ] && [ "$g" = ref_doab/goal.json ] && [ -f $s/ref_doab/goal_noseal.json ] && g=ref_doab/goal_noseal.json  # the Level-2 seal is not forced closed
echo "GOAL $s $g TWIN $tw"
echo "BUNDLE_MD5 $s $(md5sum $s/${BDIR:-acc_bundle}/isaac/scene.usda | cut -c1-8)"
OMNI_KIT_ACCEPT_EULA=YES /usr/bin/time -f "WALL %e" timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/${L1PY:-level1.py} --bundle $PWD/$s/${BDIR:-acc_bundle}/isaac --twin $PWD/$s/$tw --goal $PWD/$s/$g --out $PWD/$s/$o/level1 > $s/$o/l1.log 2>&1
echo "L1N $s $o $(grep -o "DOAB_RESULT.\{0,300\}" $s/$o/l1.log)"
