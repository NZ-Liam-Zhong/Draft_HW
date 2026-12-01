#!/bin/bash
# evaluator 2: gate Y = f7c mech_runtime 43871c51 (restick press law + _SoftJoin plug) on live fe9961e8:
# level1 suite (rt cases import the toolkit runtime) + plug rig (pull, reseat) + restick rig, base vs cand.
W=~/rss/ev2_gateY; cd ~/rss/isaac_doab/regress; L=compare_relY.log
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
python3 run_suite.py --toolkit ~/rss/isaac_doab_relY --jobs 3 --upload > $L 2>&1
echo SUITE_DONE rc=$? >> $L
cd $W; PY=~/rss/isaac/bin/python; export OMNI_KIT_ACCEPT_EULA=YES
for v in base cand; do
  timeout 1500 $PY plug_test.py --bundle $W/isaac --mech pickup_ribbon_plug --rt $W/rt_$v --hold-body --out rig/plug_$v.json > rig/plug_$v.log 2>&1; echo "plug $v rc=$?" >> ~/rss/isaac_doab/regress/$L
  timeout 1500 $PY plug_test.py --bundle $W/isaac --mech pickup_ribbon_plug --rt $W/rt_$v --hold-body --reseat --out rig/reseat_$v.json > rig/reseat_$v.log 2>&1; echo "reseat $v rc=$?" >> ~/rss/isaac_doab/regress/$L
  timeout 1500 $PY stick_test.py --rt $W/rt_$v --bundle ~/rss/ev2_gateW/new/isaac --stick protective_film_1_clear_tag_1 --hold-body --restick --edge-mm 12 --out rig/restick_$v.json > rig/restick_$v.log 2>&1; echo "restick $v rc=$?" >> ~/rss/isaac_doab/regress/$L
done
echo GATE_DONE >> ~/rss/isaac_doab/regress/$L
rm -f ~/rss/doab_level2gap/HOLD
