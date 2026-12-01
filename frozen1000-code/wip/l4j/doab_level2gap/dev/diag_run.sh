#!/bin/bash
# diag_run.sh SID ROUTINE: run a diagnostic routine (level2.py, 1 gripper, no checks) on the scene from the plan
# cache. Env: DIAG_TAG (suffix for the output dir/log), DIAG_START (start-state JSON, e.g. an op_start file).
SID=$1; RT=$2
C=~/rss/doab_level2op/_plan_cache/$SID
O=~/rss/doab_level2gap/dev/diag_${SID}_$(basename "$RT" .py)${DIAG_TAG:+_$DIAG_TAG}
mkdir -p "$O"
export OMNI_KIT_ACCEPT_EULA=YES
EXTRA=()
if [ -n "$DIAG_START" ]; then EXTRA=(--start-state "$DIAG_START"); fi
timeout 900 ~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle "$C/isaac" --twin "$C/twin" \
  --routine "$RT" --out "$O" --grippers 1 --max-seconds ${DIAG_MAXS:-30} "${EXTRA[@]}" > "$O.log" 2>&1
grep -h "DIAG" "$O.log" | sed 's/^\[routine\] //'
