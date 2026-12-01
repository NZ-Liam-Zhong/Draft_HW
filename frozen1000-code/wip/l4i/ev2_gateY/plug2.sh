#!/bin/bash
# evaluator2 gate Y: plug rig with the f7c arguments (grip 50 mm, pull 160 mm over 8 s, reseat to 0 mm), cand then base
W=~/rss/ev2_gateY; cd $W; export OMNI_KIT_ACCEPT_EULA=YES; PY=~/rss/isaac/bin/python
touch ~/rss/doab_level2gap/HOLD
for v in cand base; do
  timeout 3600 $PY plug_test.py --rt $W/rt_$v --bundle $W/isaac --mech pickup_ribbon_plug --out rig/plug2_$v.json --hold-body --grip-mm 50 --pull-mm 160 --pull-s 8 --reseat --seat-mm 0 > rig/plug2_$v.log 2>&1
  echo "plug2 $v rc=$?" >> rig/plug2.done
done
echo DONE >> rig/plug2.done
rm -f ~/rss/doab_level2gap/HOLD
