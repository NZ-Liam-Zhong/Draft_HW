#!/bin/bash
# fixer1ak: standalone L1 repeats on the live evaluator. usage: l1rep_1ak.sh SID TWIN GOAL OUTPREFIX N
cd ~/rss/fixes1x; S=$1; T=$2; G=$3; O=$4; N=${5:-3}
echo "EVAL $(md5sum ~/rss/isaac_doab/doab_eval.py | cut -c1-8) L1 $(md5sum ~/rss/isaac_doab/level1.py | cut -c1-8) BUNDLE $(md5sum $S/acc_bundle/isaac/scene.usda | cut -c1-8) GOAL $(md5sum $G | cut -c1-8)"
for k in $(seq 1 $N); do D=$S/${O}_r$k; mkdir -p $D
  OMNI_KIT_ACCEPT_EULA=YES timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $PWD/$S/acc_bundle/isaac --twin $PWD/$S/$T --goal $PWD/$G --out $PWD/$D/level1 > $D/l1.log 2>&1
  echo "L1REP $k $(grep -o "DOAB_RESULT.\{0,300\}" $D/l1.log)"; done
echo L1REP_DONE
