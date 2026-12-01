#!/bin/bash
# evaluator 2: gate W = re-gate mech_runtime fe9961e8 (f7c) after exporter 629ca18c (tape-film iterations) went live:
# level1 suite (toolkit relV = live + fe9961e8) + peel rig on the 3696 bundle exported with the iteration fix (f7ctf05/new).
W=~/rss/ev2_gateW; cd ~/rss/isaac_doab/regress
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
python3 run_suite.py --toolkit ~/rss/isaac_doab_relV --jobs 3 --upload > compare_relW.log 2>&1
echo SUITE_DONE rc=$? >> compare_relW.log
cd $W; mkdir -p rig; PY=~/rss/isaac/bin/python
for n in protective_film_1_clear_tag_1 protective_film_2_clear_tag_2; do
  for spec in "peel12 --edge-mm 12" "far --edge-mm 12 --peel-up 0.1 --peel-back 0.1" "tshear --peel-up 0 --peel-back=-0.005"; do set -- $spec; t=$1; shift
    OMNI_KIT_ACCEPT_EULA=YES timeout 1500 $PY stick_test.py --rt $W/rt_proto --bundle $W/new/isaac --stick $n --hold-body "$@" --out rig/${t}_$n.json > rig/${t}_$n.log 2>&1
    echo "$n $t rc=$?" >> ~/rss/isaac_doab/regress/compare_relW.log; done; done
echo GATE_DONE >> ~/rss/isaac_doab/regress/compare_relW.log
rm -f ~/rss/doab_level2gap/HOLD
