#!/bin/bash
# ts_l1.sh BUNDLE TWIN GOAL OUT -- level1 only
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 DOAB_POSE_MAP_TIMEOUT_S=600
mkdir -p $4; timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $1 --twin $2 --goal $3 --out $4 > $4.log 2>&1; echo "L1DONE $4"
