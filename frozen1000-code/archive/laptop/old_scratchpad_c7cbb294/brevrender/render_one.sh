#!/bin/bash
# render_one.sh <twin_name> <port> : start the scene page (full RTX renderer), run one compare from the clip camera, quit.
T=~/rss/robosimstudio/examples/live/twins/$1; P=$2
cd $T || exit 2
export OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=4 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 OMP_NUM_THREADS=4 TMPDIR=/ephemeral/tmp
mkdir -p /ephemeral/tmp
s=$(date +%s)
timeout 1500 ./ctl up --port $P --timeout 1200 > run_up.log 2>&1; u=$?
timeout 300 ./ctl status --wait >> run_up.log 2>&1
timeout 900 ./ctl compare > run_compare.log 2>&1; c=$?
timeout 120 ./ctl quit >> run_up.log 2>&1
img=$(ls -t run/cmp_*_beside.png 2>/dev/null | head -1)
echo "RESULT $1 up=$u compare=$c img=$img secs=$(( $(date +%s)-s ))"
