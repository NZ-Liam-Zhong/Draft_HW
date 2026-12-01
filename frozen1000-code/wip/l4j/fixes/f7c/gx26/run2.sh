#!/bin/bash
# run.sh LABEL... : L1 (private doab copy with liner point stats) on <LABEL>/isaac with the tri1 goal + staged twin
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 DOAB_POSE_MAP_TIMEOUT_S=600
D=$HOME/rss/fixes/f7c/gx26
for L in "$@"; do
  B=$D/$L/isaac; [ -d $B ] || B=$D/$L
  timeout 2400 $HOME/rss/isaac/bin/python $D/doab/level1.py --bundle $B --twin $D/tri1/staged_twin --goal ${GOAL:-$D/tri1/goal_used.json} --out $D/res/${RTAG:-}$L > $D/res/${RTAG:-}$L.log 2>&1
  echo "$L rc=$? $(date -u +%T)"
done
