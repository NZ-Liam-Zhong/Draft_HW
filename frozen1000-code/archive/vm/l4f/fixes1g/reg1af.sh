#!/bin/bash
# fixer1af regression: deployed isaac_pack_new.py (cd9a565b) vs isaac_pack_1ac3.py (73a3fc43), release_settle keys unset on 3cf90ff/85eb/bad9; c03acad4 with release_settle (cfg1w_a). Bucket bundles. 1 Isaac job at a time.
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
run(){ pk=$1; d=$2; s=$3; o=$4; b=$5; shift 5; w
  OMNI_KIT_ACCEPT_EULA=YES timeout 2400 ~/rss/isaac/bin/python $pk --bundle $PWD/$d/$s/$b --twin $PWD/$d/$s/twin --goal $PWD/$d/$s/ref_doab/goal.json --out $PWD/$d/$s/$o --doab ~/rss/isaac_doab --l1-even-if-gate-fails "$@" > $d/$s/$o.log 2>&1
  echo "REG $s $o $(md5sum $pk|cut -c1-8) $(grep ISAAC_PACK $d/$s/$o.log | cut -c1-300)"; }
for s in egoinfinity__3cf90ff98f704793b93d4211ebeebdcd egoinfinity__85eb86699d1a41fcb73668e001aa5e26 egoinfinity__bad9780a712c495f92dfa5cc98463e6e; do
  C=""; [ -f reg1af/cfg/$s.json ] && C="--cfg reg1af/cfg/$s.json"
  run isaac_pack_new.py reg1af $s rA bk/isaac $C
  run isaac_pack_1ac3.py reg1af $s rB bk/isaac $C
done
s=egoinfinity__c03acad4ef67418c87288feba57915d3
run isaac_pack_new.py . $s rA acc_bundle/isaac --cfg cfg1w_a/$s.json
run isaac_pack_1ac3.py . $s rB acc_bundle/isaac --cfg cfg1w_a/$s.json
[ -f $s/rB/goal.json ] && ./l1n_1ac.sh $s rB/goal.json twin rB_l1s1 | grep -o "L1N.\{0,200\}"
echo REG1AF_DONE
