#!/bin/bash
# fixer1al regression: isaac_pack_1al2.py (hinge_in_stack option) vs 71a8cdae outputs x4 (fixer1ai, same inputs), keys unset; plus the
# existing GX011128 fold config cfg1al_g (71a8cdae run = f1al_p2) re-run on 1al as f1al_y4.
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
run(){ pk=$1; d=$2; s=$3; o=$4; b=$5; shift 5; w
  OMNI_KIT_ACCEPT_EULA=YES timeout 2400 ~/rss/isaac/bin/python $pk --bundle $PWD/$d/$s/$b --twin $PWD/$d/$s/twin --goal $PWD/$d/$s/ref_doab/goal.json --out $PWD/$d/$s/$o --doab ~/rss/isaac_doab --l1-even-if-gate-fails "$@" > $d/$s/$o.log 2>&1
  echo "REG $s $o $(md5sum $pk|cut -c1-8) $(grep ISAAC_PACK $d/$s/$o.log | cut -c1-300)"; }
s=egoinfinity__3cf90ff98f704793b93d4211ebeebdcd; run isaac_pack_1al2.py reg1af $s y3 bk/isaac &
s=egoinfinity__85eb86699d1a41fcb73668e001aa5e26; run isaac_pack_1al2.py reg1af $s y3 bk/isaac; wait
s=egoinfinity__bad9780a712c495f92dfa5cc98463e6e; run isaac_pack_1al2.py reg1af $s y3 bk/isaac --cfg reg1af/cfg/$s.json &
s=egoinfinity__GX011138_6080de17c2ab; run isaac_pack_1al2.py . $s y3 acc_bundle/isaac --cfg f1ai/regcfg/$s.json; wait
S=egoinfinity__GX011128_c1649ebaf7a7
OMNI_KIT_ACCEPT_EULA=YES timeout 2400 ~/rss/isaac/bin/python isaac_pack_1al2.py --bundle $PWD/$S/f1al/e09/isaac --twin $PWD/$S/f1al/tw09 --goal $S/ref_doab/goal.json --out $S/f1al_y4 --doab ~/rss/isaac_doab --l1-even-if-gate-fails --cfg cfg1al_g/$S.json > $S/f1al_y4.log 2>&1
echo "REG $S f1al_y4 $(grep ISAAC_PACK $S/f1al_y4.log | cut -c1-200)"
echo REG1AL2_DONE
