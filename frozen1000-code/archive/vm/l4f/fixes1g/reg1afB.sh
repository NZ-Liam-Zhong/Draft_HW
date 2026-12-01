#!/bin/bash
# fixer1af: c03acad4 seal open in both rA (cd9a565b) and rB (1ac3); w3 (00:11) passed. Repeat + standalone L1 on w3 goal and rA goal.
cd ~/rss/fixes1g
s=egoinfinity__c03acad4ef67418c87288feba57915d3
./l1n_1ac.sh $s w3/goal.json twin w3_l1af | grep -o "L1N.\{0,120\}"
./l1n_1ac.sh $s rA/goal.json twin rA_l1s1 | grep -o "L1N.\{0,120\}"
for o in rA2 rB2; do pk=isaac_pack_new.py; [ $o = rB2 ] && pk=isaac_pack_1ac3.py
 OMNI_KIT_ACCEPT_EULA=YES timeout 2400 ~/rss/isaac/bin/python $pk --bundle $PWD/$s/acc_bundle/isaac --twin $PWD/$s/twin --goal $PWD/$s/ref_doab/goal.json --out $PWD/$s/$o --doab ~/rss/isaac_doab --l1-even-if-gate-fails --cfg cfg1w_a/$s.json > $s/$o.log 2>&1
 echo "REG $o $(grep -o "ISAAC_PACK.*" $s/$o.log | cut -c1-250)"; done
echo REG1AFB_DONE
