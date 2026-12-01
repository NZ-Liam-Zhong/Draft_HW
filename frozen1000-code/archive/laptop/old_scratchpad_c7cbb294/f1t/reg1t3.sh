#!/bin/bash
# fixer1t3 regression: isaac_pack_1t3.py (= 1t2 + grid closed_end_margin_m + fold_after_pack mode mouth_roll; 1t2 = 1p 289bb5ef merged with 1q fold_after_pack + 1q2 wind + rider extent; no new keys set) vs deployed 99c81933 baselines (regN / reg1n). 1 Isaac job.
cd ~/rss/fixes1c
until grep -q REG1T_DONE reg1t.out; do sleep 20; done
run(){ pk=$1; s=$2; o=$3; b=$4; shift 4
  OMNI_KIT_ACCEPT_EULA=YES timeout 2400 ~/rss/isaac/bin/python $pk --bundle $b --twin $PWD/$s/twin --goal $PWD/$s/ref_doab/goal.json --out $PWD/$s/$o --doab ~/rss/isaac_doab --l1-even-if-gate-fails "$@" > $s/$o.log 2>&1
  echo "REG $s $o $(grep ISAAC_PACK $s/$o.log | cut -c1-300)"; }
s=egoinfinity__3cf90ff98f704793b93d4211ebeebdcd; run isaac_pack_1t3.py $s reg1t3 $PWD/$s/film/isaac
s=egoinfinity__85eb86699d1a41fcb73668e001aa5e26; run isaac_pack_1t3.py $s reg1t3 $(cat $s/BUNDLE)
s=egoinfinity__bad9780a712c495f92dfa5cc98463e6e; run isaac_pack_1t3.py $s reg1t3 $(cat $s/BUNDLE) --cfg cfg/$s.json
echo REG1T3_DONE
