#!/bin/bash
# diag_run.sh SID ROUTINE [extra env...]: run a no-motion diagnostic routine on the scene's start state (plan cache)
SID=$1; RT=$2; C=~/rss/doab_level2op/_plan_cache/$SID; O=~/rss/doab_level2gap/dev/diag_${SID}_$(basename $RT .py)
mkdir -p $O; export OMNI_KIT_ACCEPT_EULA=YES
timeout 900 ~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle $C/isaac --twin $C/twin --routine $RT \
  --out $O --grippers 1 --max-seconds 30 --no-checks > $O.log 2>&1
grep -h "DIAG" $O.log | sed 's/^\[routine\] //'
