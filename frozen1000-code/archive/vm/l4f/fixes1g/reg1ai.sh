#!/bin/bash
# fixer1ai regression: 73a3fc43 (isaac_pack_new.py) vs isaac_pack_1ai.py, fold keys unset. x1 = 73a3fc43, x2 = 1ai, x3 = 73a3fc43 again (determinism control)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
run(){ pk=$1; d=$2; s=$3; o=$4; b=$5; shift 5; w
  OMNI_KIT_ACCEPT_EULA=YES timeout 2400 ~/rss/isaac/bin/python $pk --bundle $PWD/$d/$s/$b --twin $PWD/$d/$s/twin --goal $PWD/$d/$s/ref_doab/goal.json --out $PWD/$d/$s/$o --doab ~/rss/isaac_doab --l1-even-if-gate-fails "$@" > $d/$s/$o.log 2>&1
  echo "REG $s $o $(md5sum $pk|cut -c1-8) $(grep ISAAC_PACK $d/$s/$o.log | cut -c1-300)"; }
s=egoinfinity__3cf90ff98f704793b93d4211ebeebdcd
run isaac_pack_new.py reg1af $s x1 bk/isaac &
run isaac_pack_1ai.py reg1af $s x2 bk/isaac; wait
run isaac_pack_new.py reg1af $s x3 bk/isaac &
s=egoinfinity__85eb86699d1a41fcb73668e001aa5e26
run isaac_pack_new.py reg1af $s x1 bk/isaac; wait
run isaac_pack_1ai.py reg1af $s x2 bk/isaac &
s=egoinfinity__bad9780a712c495f92dfa5cc98463e6e
run isaac_pack_new.py reg1af $s x1 bk/isaac --cfg reg1af/cfg/$s.json; wait
run isaac_pack_1ai.py reg1af $s x2 bk/isaac --cfg reg1af/cfg/$s.json &
s=egoinfinity__GX011138_6080de17c2ab
run isaac_pack_new.py . $s x1 acc_bundle/isaac --cfg f1ai/regcfg/$s.json; wait
run isaac_pack_1ai.py . $s x2 acc_bundle/isaac --cfg f1ai/regcfg/$s.json
echo REG1AI_DONE
