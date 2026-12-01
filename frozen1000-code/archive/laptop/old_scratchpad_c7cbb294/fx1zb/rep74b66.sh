#!/bin/bash
# rep74b66.sh VER: 3x level1 on f1z/rep74b66/<VER>/staged (VER=new2 baseline screw exporter 01271686, new4 = clamp bc00902d)
# Question: is cmp4's 74b66 stable=False (leg_thread_0/2 carriers moved) clamp-caused or settle flakiness?
export OMNI_KIT_ACCEPT_EULA=YES; V=$1; R=$HOME/rss/fixes/f1z/rep74b66; S=$R/$V/staged
for i in 1 2 3; do
  O=$R/out_${V}_$i; mkdir -p $O
  timeout 1500 nice -n 5 $HOME/rss/isaac/bin/python $HOME/rss/isaac_doab/level1.py --bundle $S/isaac --twin $S/twin --goal $R/goal.json --out $O/level1 > $O/l1.log 2>&1
  echo "$V $i $(python3 -c "import json,sys;j=json.load(open(sys.argv[1]));print('pass',j.get('pass'),'stable',j.get('stable'),'moved',j.get('moved'))" $O/level1/level1_result.json 2>&1 | tail -1)" >> $R/rep.txt
done
