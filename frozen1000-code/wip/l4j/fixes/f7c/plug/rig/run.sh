#!/bin/bash
# run.sh LABEL RTDIR [extra args]: plug rig on 019ff06f seg_3 t0000 pickup_ribbon_plug
cd ~/rss/fixes/f7c/plug/rig; export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y PXR_WORK_THREAD_LIMIT=1
L=$1; R=$2; shift 2
timeout ${TMO:-1500} ~/rss/isaac/bin/python plug_test.py --rt $R --bundle ${BUNDLE:-$HOME/rss/fixes/f7c/plug/t0000/isaac} --mech pickup_ribbon_plug --out $L.json "$@" > $L.log 2>&1; echo "$L rc=$?"
