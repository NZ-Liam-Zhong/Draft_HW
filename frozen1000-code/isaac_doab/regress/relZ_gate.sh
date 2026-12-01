#!/bin/bash
# evaluator 2: gate Z = f7c mech_runtime f45e7e9e (restick tolerance) on live 43871c51:
# level1 suite (rt/jolt cases load the toolkit runtime) + restick rig x3 per arm on the 3696 film (wide run-to-run spread).
W=~/rss/ev2_gateY; cd ~/rss/isaac_doab/regress; L=~/rss/isaac_doab/regress/compare_relZ.log
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
python3 run_suite.py --toolkit ~/rss/isaac_doab_relZ --jobs 3 --upload > $L 2>&1
echo SUITE_DONE rc=$? >> $L
cd $W; PY=~/rss/isaac/bin/python; export OMNI_KIT_ACCEPT_EULA=YES
for i in 1 2 3; do for v in live43 c3; do
  timeout 1500 $PY stick_test.py --rt $W/rt_$v --bundle ~/rss/ev2_gateW/new/isaac --stick protective_film_1_clear_tag_1 --hold-body --restick --edge-mm 12 --out rig/restickZ_${v}_$i.json > rig/restickZ_${v}_$i.log 2>&1
  echo "restick $v $i rc=$?" >> $L; done; done
echo GATE_DONE >> $L
rm -f ~/rss/doab_level2gap/HOLD
