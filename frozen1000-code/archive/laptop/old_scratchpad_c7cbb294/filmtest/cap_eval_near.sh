#!/bin/bash
# cap_eval.sh: patched export + depenetration cap V (0.2 / 0.5) on the bagging scenes: isaac_check, L1, bag goal/drop
E=~/rss/filmtest/patch_eval; cd $E; export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1
for V in ${CAP_VARIANTS:-0.5 0.2}; do VN=cap$V; NEAR=""; case $V in near*) NEAR=${V#near}; V=0.05;; esac
for S in egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382 egoinfinity__fcf71dbdd2ef4d87811873388324f9e9 egoinfinity__d678405760db4f82855fd276fce34f86 egoinfinity__cb12f671cc7a4be5b1c1e3b33fde2d6d egoinfinity__36c262a51c5c4457a00484b3f96603c2 egoinfinity__26d5f0149cbb4564b69b189133dd4c96; do
  B=$E/exp/$VN/$S; G=$E/goals/$S/doability/goal.json
  ~/rss/isaac/bin/python.real mkcap.py exp/patched/$S $V $B $NEAR
  mkdir -p logs/$VN/$S l1/$VN/$S bag/$VN
  timeout 1200 ~/rss/isaac/bin/python pipe_patched/rss_isaac_export/isaac_check.py $B --gpu 0 > logs/$VN/$S/isaac_check.log 2>&1
  timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $B --twin twins/$S --goal $G --out l1/$VN/$S > l1/$VN/$S/run.log 2>&1
  PAIRS=$(python3 bag_pairs.py twins/$S exp/base/$S/manifest.json)
  timeout 900 ~/rss/isaac/bin/python bag_test.py --bundle $B --twin twins/$S --pairs "$PAIRS" --mode goal --goal $G --out bag/$VN/${S}_goal.json > bag/$VN/${S}_goal.log 2>&1
  i=0; for P in $(echo $PAIRS | tr "," " "); do i=$((i+1)); [ $i -gt 2 ] && break
    timeout 900 ~/rss/isaac/bin/python bag_test.py --bundle $B --twin twins/$S --pairs "$P" --mode drop --out bag/$VN/${S}_drop-$i.json > bag/$VN/${S}_drop-$i.log 2>&1; done
  echo "$VN $S done"
done; done
echo CAPNEARDONE
