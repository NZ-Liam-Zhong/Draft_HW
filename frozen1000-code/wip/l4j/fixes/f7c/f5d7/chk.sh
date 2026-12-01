#!/bin/bash
# chk.sh VAR : isaac_check (live a81883ce) on v/VAR/isaac -> v/VAR/chk
export OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1
cd "$(dirname "$0")"; V=$1; mkdir -p v/$V/chk
timeout 1800 ~/rss/isaac/bin/python ~/rss/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py v/$V/isaac > v/$V/chk.log 2>&1; echo "rc=$?" >> v/$V/chk.log
