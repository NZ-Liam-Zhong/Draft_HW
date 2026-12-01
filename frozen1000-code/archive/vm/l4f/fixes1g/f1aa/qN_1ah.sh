#!/bin/bash
# fixer1ah: Release N re-gate of 2dc16d71 (qL2d.sh rN1) + 2 extra standalone L1 repeats on the same goal (stability variance)
cd ~/rss/fixes1g/f1aa; ./qL2d.sh rN1
S=~/rss/fixes1g/egoinfinity__2dc16d710a1942b8bec0a8cfe82b0f5f
if [ -f $S/rN1/goal.json ]; then for k in 2 3; do mkdir -p $S/rN1_l1r$k
  OMNI_KIT_ACCEPT_EULA=YES timeout 1200 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $S/acc_bundle/isaac --twin $S/twin_d95 --goal $S/rN1/goal.json --out $S/rN1_l1r$k/level1 > $S/rN1_l1r$k/l1.log 2>&1
  echo "L1REP$k $(grep -o "DOAB_RESULT.\{0,400\}" $S/rN1_l1r$k/l1.log)"; done; fi
echo QN_DONE
