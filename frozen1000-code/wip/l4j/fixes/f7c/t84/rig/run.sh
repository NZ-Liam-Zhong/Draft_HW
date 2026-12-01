#!/bin/bash
# run.sh LABEL MODES
export OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1
cd /home/test/rss/fixes/f7c/t84/rig; timeout 1500 ~/rss/isaac/bin/python -P rig.py /home/test/rss/fixes/f7c/t84/in/t84c/scenes/S3air/isaac/scene.usda /home/test/rss/fixes/f7c/t84/in/t84c/scenes/S3air/case_goal.npy $1.json $2 > $1.log 2>&1; echo "rc=$?" >> $1.log
