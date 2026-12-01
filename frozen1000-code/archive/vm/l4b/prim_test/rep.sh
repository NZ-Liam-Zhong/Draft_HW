#!/bin/bash
# rep.sh WORKDIR BUNDLE OUTNAME GRIPMODE [extra]   replay an agent routine with the new harness copy
w=$1; b=$2; o=$3; m=$4; shift 4
cd $w
OMNI_KIT_ACCEPT_EULA=YES timeout 1500 ~/rss/isaac/bin/python $HOME/rss/prim_test/l2new/level2.py --doab-dir $HOME/rss/isaac_doab \
  --bundle $b --twin . --start-state doability/start_goal.json --routine ${ROUTINE:-doability/routine.py} --grippers ${NG:-1} \
  --out doability/$o --max-seconds 600 --grip-mode $m "$@" > doability/$o.log 2>&1
echo "done $o rc=$?" >> doability/$o.log
