#!/bin/bash
export OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1
cd "$(dirname "$0")"; timeout 1200 ~/rss/isaac/bin/python -P synth.py s_$1.json $2 > s_$1.log 2>&1; echo "rc=$?" >> s_$1.log
