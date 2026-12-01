#!/bin/bash
# fixer1p on l4h (1 Isaac job at a time): pack (deployed packer) + standalone L1 on the ACCEPTED film export, with the twin variant
cd ~/rss/fixes1g
run(){ s=$1; tw=$2; o=$3; C=""; [ -f cfg1p/$s.json ] && C="--cfg cfg1p/$s.json"
  rm -rf $s/acc_bundle; mkdir -p $s/acc_bundle; gcloud storage rsync -r -q gs://rss-frozen1000-sync/film_reexport/out/$s/isaac $s/acc_bundle/isaac
  echo "BUNDLE $s $(md5sum $s/acc_bundle/isaac/scene.usda | cut -c1-8)"
  OMNI_KIT_ACCEPT_EULA=YES timeout 2400 ~/rss/isaac/bin/python isaac_pack_new.py --bundle $PWD/$s/acc_bundle/isaac --twin $PWD/$s/$tw --goal $PWD/$s/ref_doab/goal.json --out $PWD/$s/$o --doab ~/rss/isaac_doab --l1-even-if-gate-fails $C > $s/$o.log 2>&1
  echo "PACK $s $o $(grep ISAAC_PACK $s/$o.log | cut -c1-700)"
  if [ -f $s/$o/goal.json ]; then
    OMNI_KIT_ACCEPT_EULA=YES timeout 1200 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $PWD/$s/acc_bundle/isaac --twin $PWD/$s/$tw --goal $PWD/$s/$o/goal.json --out $PWD/$s/$o/level1_acc > $s/$o/l1_acc.log 2>&1
    echo "L1ACC $s $(grep -o "DOAB_RESULT.\{0,300\}" $s/$o/l1_acc.log)"
  fi; }
run egoinfinity__2dc16d710a1942b8bec0a8cfe82b0f5f twin_d95 q1
run egoinfinity__705bcec19338431896d11305420affa1 twin_w112 q1
echo Q1P_ALL
